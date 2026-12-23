import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/api/api_client.dart';
import 'package:safar/auth/token_store.dart';
import 'package:safar/onboarding/onboarding_answers.dart';
import 'package:safar/onboarding/onboarding_controller.dart';
import 'package:safar/onboarding/onboarding_store.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

void main() {
  late FakeHttpAdapter http;
  late ApiClient api;
  late MemoryOnboardingStore store;
  final today = DateTime(2026, 11, 5);

  setUp(() async {
    http = FakeHttpAdapter()
      ..on(
        'GET',
        '/onboarding/options',
        (_) => const FakeResponse(200, optionsJson),
      );
    final tokens = MemoryTokenStore(
      const StoredTokens(accessToken: 'jwt', refreshToken: 'r'),
    );
    api = ApiClient(
      baseUrl: 'http://backend.test',
      tokenStore: tokens,
      dio: Dio()..httpClientAdapter = http,
    );
    store = MemoryOnboardingStore();
  });

  test('school search sends the login token and trimmed query', () async {
    await api.onboardingOptions(schoolQuery: ' Oak ');
    final request = http.requests.single;
    expect(request.headers['Authorization'], 'Bearer jwt');
    expect(request.query['q'], 'Oak');
  });

  OnboardingController make({
    String user = userId,
    bool sibling = false,
    KnownGuardian? guardian,
  }) => OnboardingController(
    api: api,
    store: store,
    userId: user,
    phone: userPhone,
    forSibling: sibling,
    knownGuardian: guardian,
    today: () => today,
  );

  void fillAll(OnboardingController c) => c.update(
    (a) => a
      ..consentTerms = true
      ..consentAudio = true
      ..guardianName = ' Amina '
      ..guardianRelationship = 'mother'
      ..childName = ' Ali '
      ..dateOfBirth = DateTime(2018, 5, 1)
      ..area = 'lahore'
      ..schooling = 'school'
      ..schoolId = 'a1b2c3d4-0000-4000-8000-000000000001'
      ..schoolName = 'City School'
      ..grade = '3'
      ..homeLanguages = ['urdu', 'punjabi']
      ..avatar = 'owl',
  );

  group('steps', () {
    test(
      'first child: guardian question, school questions only for school',
      () {
        final c = make();
        expect(c.steps, isNot(contains(OnboardingStep.school)));
        expect(c.steps.first, OnboardingStep.consent);
        expect(c.steps[1], OnboardingStep.guardian);
        expect(c.steps.last, OnboardingStep.review);
        c.update((a) => a.schooling = 'school');
        expect(
          c.steps,
          containsAllInOrder([
            OnboardingStep.schooling,
            OnboardingStep.school,
            OnboardingStep.grade,
            OnboardingStep.homeLanguages,
          ]),
        );
        expect(c.steps.length, 12);
      },
    );

    test('a sibling with a known guardian skips the guardian question', () {
      final c = make(
        sibling: true,
        guardian: const KnownGuardian(
          userId: userId,
          name: 'Amina',
          relationship: 'mother',
        ),
      );
      expect(c.steps, isNot(contains(OnboardingStep.guardian)));
      expect(c.steps, contains(OnboardingStep.consent), reason: 'per child');
    });
  });

  group('validation', () {
    test('each required question says what is missing', () {
      final c = make();
      expect(c.issueFor(OnboardingStep.consent), StepIssue.termsRequired);
      expect(
        c.issueFor(OnboardingStep.guardian),
        StepIssue.guardianNameRequired,
      );
      c.update((a) => a.guardianName = 'Amina');
      expect(
        c.issueFor(OnboardingStep.guardian),
        StepIssue.relationshipRequired,
      );
      expect(c.issueFor(OnboardingStep.childName), StepIssue.childNameRequired);
      c.update((a) => a.childName = '   ');
      expect(c.issueFor(OnboardingStep.childName), StepIssue.childNameRequired);
      expect(
        c.issueFor(OnboardingStep.dateOfBirth),
        StepIssue.dateOfBirthRequired,
      );
      expect(c.issueFor(OnboardingStep.area), StepIssue.choiceRequired);
      expect(
        c.issueFor(OnboardingStep.homeLanguages),
        StepIssue.languagesRequired,
      );
      expect(c.issueFor(OnboardingStep.gender), isNull, reason: 'optional');
      expect(c.issueFor(OnboardingStep.avatar), isNull, reason: 'optional');
    });

    test('ages 5 to 12 only, on the exact birthdays', () {
      final c = make();
      void dob(DateTime d) => c.update((a) => a.dateOfBirth = d);
      dob(DateTime(2021, 11, 5)); // turns 5 today
      expect(c.issueFor(OnboardingStep.dateOfBirth), isNull);
      dob(DateTime(2021, 11, 6)); // still 4
      expect(c.issueFor(OnboardingStep.dateOfBirth), StepIssue.ageOutsideRange);
      dob(DateTime(2013, 11, 6)); // 12 until tomorrow
      expect(c.issueFor(OnboardingStep.dateOfBirth), isNull);
      dob(DateTime(2013, 11, 5)); // turns 13 today
      expect(c.issueFor(OnboardingStep.dateOfBirth), StepIssue.ageOutsideRange);
    });

    test('school: a picked school or a typed new name', () {
      final c = make()..update((a) => a.schooling = 'school');
      expect(c.issueFor(OnboardingStep.school), StepIssue.schoolRequired);
      c.update((a) => a.schoolId = 'x');
      expect(c.issueFor(OnboardingStep.school), isNull);
      c.update(
        (a) => a
          ..schoolIsNew = true
          ..schoolName = ' ',
      );
      expect(c.issueFor(OnboardingStep.school), StepIssue.schoolRequired);
      c.update((a) => a.schoolName = 'New School');
      expect(c.issueFor(OnboardingStep.school), isNull);
    });

    test('next() stays put and shows the issue; optional questions skip', () {
      final c = make();
      expect(c.next(), isFalse);
      expect(c.step, OnboardingStep.consent);
      expect(c.shownIssue, StepIssue.termsRequired);
      fillAll(c);
      c.goTo(OnboardingStep.gender);
      c.skip();
      expect(c.step, OnboardingStep.avatar);
      expect(c.answers.gender, isNull);
      c.skip();
      expect(c.answers.avatar, isNull, reason: 'skip clears the answer');
      expect(c.step, OnboardingStep.review);
      expect(c.back(), isTrue);
      expect(c.step, OnboardingStep.avatar);
    });
  });

  group('draft', () {
    test('survives a restart: answers and the question on screen', () async {
      final first = make();
      fillAll(first);
      first.goTo(OnboardingStep.homeLanguages);
      await Future<void>.delayed(Duration.zero);

      final second = make();
      await second.load();

      expect(second.step, OnboardingStep.homeLanguages);
      expect(second.answers.childName, ' Ali ');
      expect(second.answers.dateOfBirth, DateTime(2018, 5, 1));
      expect(second.answers.homeLanguages, ['urdu', 'punjabi']);
      expect(second.answers.consentAudio, isTrue);
      expect(second.options?.areas, contains('lahore'));
    });

    test(
      'is never shown to another user or to the other kind of run',
      () async {
        fillAll(make());
        await Future<void>.delayed(Duration.zero);

        final other = make(user: 'someone-else');
        await other.load();
        expect(other.answers.childName, isEmpty);

        final sibling = make(sibling: true);
        await sibling.load();
        expect(sibling.answers.childName, isEmpty);
      },
    );

    test('is cleared on success, and the guardian is remembered', () async {
      http.on(
        'POST',
        '/onboarding',
        (_) => const FakeResponse(200, {
          'guardian_id': 'g1',
          'child_id': 'c1',
          'age_band': '8_10',
        }),
      );
      final c = make();
      fillAll(c);
      final result = await c.submit(locale: 'ur');

      expect(result?.childId, 'c1');
      expect(await store.readDraft(userId), isNull);
      final g = await store.readGuardian(userId);
      expect(g?.name, 'Amina');
      expect(g?.relationship, 'mother');
    });
  });

  group('request', () {
    test('uses the signed-in phone and trims names', () {
      final c = make();
      fillAll(c);
      final body = c.answers.toRequest(guardianPhone: userPhone, locale: 'ur');
      expect(body['guardian_phone'], userPhone);
      expect(body['guardian_name'], 'Amina');
      expect(body['child_name'], 'Ali');
      expect(body['date_of_birth'], '2018-05-01');
      expect(body['school_id'], 'a1b2c3d4-0000-4000-8000-000000000001');
      expect(body.containsKey('school_name'), isFalse);
      expect(body['grade'], '3');
      expect(body['consent'], {
        'terms': true,
        'audio': true,
        'video': false,
        'teacher_share': false,
      });
      expect(body['locale'], 'ur');
    });

    test('a new school sends its name; home school sends no school fields', () {
      final a = OnboardingAnswers()
        ..schooling = 'school'
        ..schoolIsNew = true
        ..schoolName = ' Green Valley '
        ..grade = 'prep';
      var body = a.toRequest(guardianPhone: userPhone, locale: 'en');
      expect(body['school_name'], 'Green Valley');
      expect(body.containsKey('school_id'), isFalse);

      a.schooling = 'home_school';
      body = a.toRequest(guardianPhone: userPhone, locale: 'en');
      expect(body.keys, isNot(contains('school_name')));
      expect(body.keys, isNot(contains('grade')));
    });

    test('a sibling sends the remembered guardian answers', () async {
      http.on(
        'POST',
        '/onboarding',
        (_) => const FakeResponse(200, {
          'guardian_id': 'g1',
          'child_id': 'c2',
          'age_band': '5_7',
        }),
      );
      final c = make(
        sibling: true,
        guardian: const KnownGuardian(
          userId: userId,
          name: 'Amina',
          relationship: 'mother',
        ),
      );
      fillAll(c);
      c.update(
        (a) => a
          ..guardianName = ''
          ..guardianRelationship = null,
      );
      await c.submit(locale: 'en');
      final body = http.requests.last.data as Map;
      expect(body['guardian_name'], 'Amina');
      expect(body['guardian_relationship'], 'mother');
    });
  });

  test(
    'guardian prefill preserves edits made while the request is pending',
    () async {
      http.latency = const Duration(milliseconds: 10);
      http.on(
        'GET',
        '/me/guardian-profile',
        (_) => const FakeResponse(200, {
          'name': 'Saved guardian',
          'relationship': 'father',
        }),
      );
      final c = make(sibling: true);
      final pending = c.prefillGuardian();
      c.update((a) => a.guardianName = 'My edit');
      c.update((a) => a.guardianName = '');
      await pending;
      expect(c.answers.guardianName, '');
      expect(c.answers.guardianRelationship, 'father');
    },
  );

  test('missing guardian profile leaves manual onboarding available', () async {
    final c = make();
    await c.prefillGuardian();
    expect(c.answers.guardianName, '');
    expect(c.answers.guardianRelationship, isNull);
    expect(c.steps, contains(OnboardingStep.guardian));
  });

  group('422 mapping', () {
    final all = OnboardingStep.values.toSet();
    List<String>? messages(List<FieldError>? errors) =>
        errors?.map((error) => error.message).toList();

    test('fields map to their questions; Pydantic prefixes are dropped', () {
      final mapped = mapFieldErrors([
        const FieldError(['child_name'], 'Field required'),
        const FieldError([
          'area',
        ], "Value error, area must be one of ('karachi',)"),
        const FieldError([
          'consent',
          'terms',
        ], 'Value error, consent terms must be accepted'),
        const FieldError(['school_name'], 'too long'),
        const FieldError([
          'guardian_phone',
        ], 'not a valid Pakistani mobile number'),
      ], available: all);
      expect(messages(mapped[OnboardingStep.childName]), ['Field required']);
      expect(messages(mapped[OnboardingStep.area]), [
        "area must be one of ('karachi',)",
      ]);
      expect(messages(mapped[OnboardingStep.consent]), [
        'consent terms must be accepted',
      ]);
      expect(messages(mapped[OnboardingStep.school]), ['too long']);
      expect(messages(mapped[OnboardingStep.review]), [
        'not a valid Pakistani mobile number',
      ]);
    });

    test('body-level errors are placed by their wording', () {
      final mapped = mapFieldErrors([
        const FieldError(
          [],
          'Value error, date of birth implies age 13, which is outside the supported range 5-12',
        ),
        const FieldError(
          [],
          "Value error, school_id or school_name is required when schooling is 'school'",
        ),
        const FieldError([], 'school_id not found'),
        const FieldError([], 'something else'),
      ], available: all);
      expect(mapped[OnboardingStep.dateOfBirth], hasLength(1));
      expect(mapped[OnboardingStep.school], hasLength(2));
      expect(messages(mapped[OnboardingStep.review]), ['something else']);
    });

    test('a question not in this run goes to the review screen', () {
      final mapped = mapFieldErrors([
        const FieldError(['guardian_name'], 'Field required'),
      ], available: all.difference({OnboardingStep.guardian}));
      expect(messages(mapped[OnboardingStep.review]), ['Field required']);
    });

    test('FieldError.parse reads FastAPI bodies', () {
      final errors = FieldError.parse({
        'detail': [
          {
            'loc': ['body', 'consent', 'terms'],
            'msg': 'bad',
            'type': 'value_error',
          },
          {
            'loc': ['body'],
            'msg': 'whole',
            'type': 'value_error',
          },
        ],
      });
      expect(errors[0].path, ['consent', 'terms']);
      expect(errors[1].path, isEmpty);
      expect(
        FieldError.parse({'detail': 'school_id not found'}).single.path,
        isEmpty,
      );
    });

    test('a 422 jumps to the first question with a message', () async {
      http.on(
        'POST',
        '/onboarding',
        (_) => const FakeResponse(422, {
          'detail': [
            {
              'loc': ['body', 'home_languages'],
              'msg': 'bad language',
              'type': 'x',
            },
            {
              'loc': ['body', 'date_of_birth'],
              'msg': 'bad date',
              'type': 'x',
            },
          ],
        }),
      );
      final c = make();
      fillAll(c);
      c.goTo(OnboardingStep.review);
      final result = await c.submit(locale: 'en');

      expect(result, isNull);
      expect(c.submitStatus, SubmitStatus.failed);
      expect(c.step, OnboardingStep.dateOfBirth);
      expect(
        c.serverErrors[OnboardingStep.homeLanguages]?.single.message,
        'bad language',
      );
      expect(await store.readDraft(userId), isNotNull, reason: 'kept');

      c.update((a) => a.dateOfBirth = DateTime(2018, 6, 1));
      expect(c.serverErrors.containsKey(OnboardingStep.dateOfBirth), isFalse);
    });

    test('submitting with a gap goes to that question instead', () async {
      final c = make();
      fillAll(c);
      c.update((a) => a.area = null);
      expect(await c.submit(locale: 'en'), isNull);
      expect(c.step, OnboardingStep.area);
      expect(http.requests.where((r) => r.path == '/onboarding'), isEmpty);
    });
  });
}
