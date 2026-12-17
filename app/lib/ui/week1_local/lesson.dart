import 'package:flutter/material.dart';

import '../activity_clay.dart';

typedef Copy = ({String en, String ur, String roman});
Copy copy(String en, String ur, String roman) => (en: en, ur: ur, roman: roman);

String localText(Locale locale, Copy text) {
  if (locale.languageCode != 'ur') return text.en;
  return locale.scriptCode == 'Latn' ? text.roman : text.ur;
}

String localProgress(Locale locale, int current, int total) => localText(
  locale,
  copy(
    '$current of $total',
    '$total میں سے $current',
    '$total mein se $current',
  ),
);

class Choice {
  const Choice(this.label, this.value, {this.icon, this.tint});

  final Copy label;
  final String value;
  final IconData? icon;
  final Color? tint;
}

typedef Answer = ({String type, Map<String, Object?> payload, bool finish});

Answer response(Map<String, Object?> payload, {bool finish = false}) =>
    (type: 'response', payload: payload, finish: finish);

class Step {
  const Step({
    required this.id,
    required this.prompt,
    required this.choices,
    required this.answer,
    this.scene,
    this.audio,
    this.icon,
    this.emotion,
    this.taps = 1,
  });

  final String id;
  final Copy prompt;
  final List<Choice> choices;
  final Answer Function(List<String> selections, int elapsedMs, bool replayed)
  answer;
  final Copy? scene;
  final String? audio;
  final IconData? icon;
  final String? emotion;
  final int taps;
}

typedef Lesson = ({
  Copy instructions,
  ActivityArt art,
  IconData icon,
  List<Step> steps,
});

final facePrompt = copy(
  'How do they feel?',
  'وہ کیسا محسوس کر رہے ہیں؟',
  'Woh kaisa mehsoos kar rahe hain?',
);
final emotions = [
  Choice(copy('Happy', 'خوش', 'Khush'), 'happy'),
  Choice(copy('Sad', 'اداس', 'Udaas'), 'sad'),
  Choice(copy('Angry', 'ناراض', 'Naraz'), 'angry'),
  Choice(copy('Surprised', 'حیران', 'Hairan'), 'surprised'),
];

Lesson emotionLesson(int day) {
  final order = day == 6
      ? const [3, 1, 0, 2, 1, 3, 2, 0, 3, 0, 2, 1, 0, 1, 3]
      : const [0, 2, 1, 3, 2, 0, 3, 1, 2, 1, 0, 3, 1, 3, 0];
  return (
    instructions: copy(
      'Look at the face and choose the feeling it seems to show.',
      'چہرہ دیکھیں اور چنیں کہ اس پر کون سا احساس نظر آتا ہے۔',
      'Chehra dekhein aur chunein ke us par kaunsa ehsaas nazar aata hai.',
    ),
    art: ActivityArt.words,
    icon: Icons.face_rounded,
    steps: [
      for (final (index, emotion) in order.indexed)
        Step(
          id: 'face-$day-$index',
          prompt: facePrompt,
          emotion: emotions[emotion].value,
          choices: List.generate(4, (i) => emotions[(i + index + day) % 4]),
          answer: (selected, ms, _) => response({
            'target': emotions[emotion].value,
            'selected': selected.single,
            'reaction_ms': ms,
          }),
        ),
    ],
  );
}

final listenInstructions = copy(
  'Listen in English, then choose your answer.',
  'انگریزی میں سنیں، پھر جواب چنیں۔',
  'Angrezi mein sunein, phir jawab chunein.',
);
final listenStory = copy(
  'Listen to the story.',
  'کہانی سنیں۔',
  'Kahani sunein.',
);
final listenFirst = copy('Listen first.', 'پہلے سنیں۔', 'Pehle sunein.');

typedef Question = ({
  Copy text,
  List<Copy> options,
  int correct,
  bool inferential,
  bool social,
});

Question question(
  Copy text,
  List<Copy> options,
  int correct, {
  bool inferential = false,
  bool social = false,
}) => (
  text: text,
  options: options,
  correct: correct,
  inferential: inferential,
  social: social,
);

final stories = <List<Question>>[
  [
    question(
      copy(
        'What did Mina bring outside?',
        'مینا باہر کیا لائی؟',
        'Mina bahar kya layi?',
      ),
      [
        copy('A ball', 'گیند', 'Gaind'),
        copy('A kite', 'پتنگ', 'Patang'),
        copy('A book', 'کتاب', 'Kitaab'),
      ],
      1,
    ),
    question(
      copy(
        'Why did Mina wait?',
        'مینا نے انتظار کیوں کیا؟',
        'Mina ne intezar kyun kiya?',
      ),
      [
        copy('The rain was heavy', 'بارش تیز تھی', 'Barish tez thi'),
        copy('She lost the kite', 'پتنگ کھو گئی', 'Patang kho gayi'),
        copy('It was bedtime', 'سونے کا وقت تھا', 'Sonay ka waqt tha'),
      ],
      0,
      inferential: true,
    ),
  ],
  [
    question(
      copy(
        'What fell out of the bag?',
        'تھیلے سے کیا گرا؟',
        'Thailay se kya gira?',
      ),
      [
        copy('A cup', 'پیالی', 'Piyali'),
        copy('A spoon', 'چمچ', 'Chamach'),
        copy('An orange', 'مالٹا', 'Malta'),
      ],
      2,
    ),
    question(
      copy(
        'Why did Dani pick it up?',
        'دانی نے اسے کیوں اٹھایا؟',
        'Dani ne isay kyun uthaya?',
      ),
      [
        copy(
          'To help his friend',
          'دوست کی مدد کے لیے',
          'Dost ki madad ke liye',
        ),
        copy('To hide it', 'اسے چھپانے کے لیے', 'Isay chhupanay ke liye'),
        copy(
          'To throw it away',
          'اسے پھینکنے کے لیے',
          'Isay phainknay ke liye',
        ),
      ],
      0,
      inferential: true,
      social: true,
    ),
  ],
  [
    question(
      copy(
        'Where did the bird sit?',
        'پرندہ کہاں بیٹھا؟',
        'Parinda kahan baitha?',
      ),
      [
        copy('On a chair', 'کرسی پر', 'Kursi par'),
        copy('On a branch', 'شاخ پر', 'Shaakh par'),
        copy('Under a table', 'میز کے نیچے', 'Maiz ke neechay'),
      ],
      1,
    ),
    question(
      copy(
        'Why did Hiba step back?',
        'ہبہ پیچھے کیوں ہٹی؟',
        'Hiba peechhay kyun hati?',
      ),
      [
        copy(
          'To give the bird space',
          'پرندے کو جگہ دینے کے لیے',
          'Parinday ko jagah denay ke liye',
        ),
        copy(
          'To find a shoe',
          'جوتا ڈھونڈنے کے لیے',
          'Joota dhoondnay ke liye',
        ),
        copy(
          'To close the window',
          'کھڑکی بند کرنے کے لیے',
          'Khirki band karnay ke liye',
        ),
      ],
      0,
      inferential: true,
    ),
  ],
  [
    question(
      copy(
        'What was missing from the box?',
        'ڈبے سے کیا غائب تھا؟',
        'Dabbay se kya ghaib tha?',
      ),
      [
        copy('A blue crayon', 'نیلا رنگ', 'Neela rang'),
        copy('A paper star', 'کاغذی ستارہ', 'Kaghazi sitara'),
        copy('A yellow crayon', 'پیلا رنگ', 'Peela rang'),
      ],
      2,
    ),
    question(
      copy(
        'Why did Sara share her crayon?',
        'سارہ نے اپنا رنگ کیوں دیا؟',
        'Sara ne apna rang kyun diya?',
      ),
      [
        copy(
          'So they could finish together',
          'تاکہ دونوں مل کر کام مکمل کریں',
          'Taake dono mil kar kaam mukammal karein',
        ),
        copy(
          'To stop drawing',
          'تصویر بنانا روکنے کے لیے',
          'Tasveer banana roknay ke liye',
        ),
        copy(
          'To throw it away',
          'اسے پھینکنے کے لیے',
          'Isay phainknay ke liye',
        ),
      ],
      0,
      inferential: true,
      social: true,
    ),
  ],
];

List<Choice> numberedChoices(List<Copy> options) => [
  for (final (index, label) in options.indexed) Choice(label, '$index'),
];

Lesson storyLesson(int day) => (
  instructions: listenInstructions,
  icon: Icons.auto_stories_rounded,
  art: ActivityArt.words,
  steps: [
    for (final story in (day == 6 ? [2, 3] : [0, 1]))
      for (final (index, prompt) in stories[story].indexed)
        Step(
          id: 'story-$story-$index',
          prompt: prompt.text,
          audio: 'story-$story',
          choices: numberedChoices(prompt.options),
          answer: (chosen, _, replayed) => response({
            'correct': chosen.single == '${prompt.correct}',
            'question_type': prompt.inferential ? 'inferential' : 'literal',
            'social': prompt.social,
            'after_replay': replayed,
          }),
        ),
  ],
);

final shapes = [
  Choice(
    copy('Star', 'ستارہ', 'Sitara'),
    'star',
    icon: Icons.star_rounded,
    tint: const Color(0xFFB86B08),
  ),
  Choice(
    copy('Circle', 'دائرہ', 'Daira'),
    'circle',
    icon: Icons.circle,
    tint: const Color(0xFF347B68),
  ),
  Choice(
    copy('Square', 'چوکور', 'Chokor'),
    'square',
    icon: Icons.square_rounded,
    tint: const Color(0xFF7751A1),
  ),
];

const instructionOrder = [
  ['star', 'circle'],
  ['square', 'star'],
  ['circle', 'square'],
  ['star', 'square', 'circle'],
  ['circle', 'star', 'square'],
  ['square', 'circle', 'star'],
  ['circle', 'square', 'star', 'circle'],
  ['star', 'circle', 'square', 'star'],
];

Lesson instructionsLesson() => (
  instructions: copy(
    'Listen in English. Tap the shapes in the order you hear. A shape can come up twice.',
    'انگریزی میں سنیں۔ شکلوں کو سنی ہوئی ترتیب میں دبائیں۔ ایک شکل دو بار آ سکتی ہے۔',
    'Angrezi mein sunein. Shaklein suni hui tarteeb mein dabayein. Aik shakal do baar aa sakti hai.',
  ),
  art: ActivityArt.pattern,
  icon: Icons.hearing_rounded,
  steps: [
    for (final item in shapes)
      Step(
        id: 'vocab-${item.value}',
        prompt: copy(
          'Choose the shape you heard.',
          'سنی ہوئی شکل چنیں۔',
          'Suni hui shakal chunein.',
        ),
        audio: 'vocab-${item.value}',
        choices: shapes,
        answer: (picks, _, _) => response({
          'phase': 'vocab_check',
          'correct': picks.single == item.value,
        }),
      ),
    for (final (i, order) in instructionOrder.indexed)
      Step(
        id: 'steps-$i',
        prompt: copy(
          'Tap the shapes in order.',
          'شکلوں کو ترتیب سے دبائیں۔',
          'Shaklein tarteeb se dabayein.',
        ),
        audio: 'steps-$i',
        choices: shapes,
        taps: order.length,
        answer: (picks, ms, _) => response({
          'n_steps': order.length,
          'steps_followed': picks.indexed
              .where((pick) => pick.$2 == order[pick.$1])
              .length,
          'reaction_ms': ms,
        }),
      ),
  ],
);

final tryChoice = Choice(
  copy('Try again', 'دوبارہ کوشش کریں', 'Dobara koshish karein'),
  'retry',
  icon: Icons.refresh_rounded,
);
final differentChoice = Choice(
  copy('Do something else', 'کچھ اور کریں', 'Kuch aur karein'),
  'skip',
  icon: Icons.arrow_forward_rounded,
);
final addBlock = Choice(
  copy('Place a block', 'بلاک رکھیں', 'Block rakhein'),
  'place',
  icon: Icons.add_box_rounded,
);

Lesson towerLesson(int day, bool setback) {
  final round = day == 7
      ? 2
      : day == 5
      ? 1
      : 0;
  final levels = [
    Choice(
      copy('Practice', 'مشق', 'Mashq'),
      'practice',
      icon: Icons.looks_one_rounded,
    ),
    Choice(
      copy('Fun', 'مزے دار', 'Mazay daar'),
      'fun',
      icon: Icons.looks_two_rounded,
    ),
    Choice(
      copy('Big challenge', 'بڑا چیلنج', 'Bara challenge'),
      'big_challenge',
      icon: Icons.looks_3_rounded,
    ),
  ];
  final towerActions = [
    Choice(
      copy('Wide base', 'چوڑی بنیاد', 'Chauri bunyaad'),
      'wide',
      icon: Icons.view_agenda_rounded,
    ),
    Choice(
      copy('Narrow base', 'پتلی بنیاد', 'Patli bunyaad'),
      'narrow',
      icon: Icons.view_day_rounded,
    ),
    Choice(
      copy('Tiny base', 'چھوٹی بنیاد', 'Chhoti bunyaad'),
      'tiny',
      icon: Icons.stop_rounded,
    ),
  ];
  return (
    instructions: copy(
      'Build a little tower from clay blocks.',
      'بلاکوں سے ایک چھوٹا ٹاور بنائیں۔',
      'Blockon se aik chhota tower banayein.',
    ),
    art: ActivityArt.pattern,
    icon: Icons.stacked_bar_chart_rounded,
    steps: setback
        ? [
            Step(
              id: 'build-$day',
              prompt: copy(
                'Put the last block on top.',
                'آخری بلاک اوپر رکھیں۔',
                'Aakhri block oopar rakhein.',
              ),
              choices: [addBlock],
              icon: Icons.stacked_bar_chart_rounded,
              answer: (_, _, _) => (
                type: 'tap',
                payload: {'action': 'place_block', 'setback_id': 'tower-$day'},
                finish: false,
              ),
            ),
            Step(
              id: 'setback-$day',
              prompt: copy(
                'The blocks fell. Would you like to try again or move on?',
                'بلاک گر گئے۔ دوبارہ کوشش کریں گے یا آگے بڑھیں گے؟',
                'Block gir gaye. Dobara koshish karein ge ya aagay barhein ge?',
              ),
              choices: [tryChoice, differentChoice],
              icon: Icons.view_comfy_rounded,
              answer: (picks, ms, _) => (
                type: picks.single == 'retry' ? 'retry' : 'skip',
                payload: {
                  'setback_id': 'tower-$day',
                  if (picks.single == 'retry') 'time_to_retry_ms': ms,
                },
                finish: picks.single == 'skip',
              ),
            ),
            Step(
              id: 'rebuild-$day',
              prompt: copy(
                'Stack them again.',
                'دوبارہ بلاک لگائیں۔',
                'Dobara block lagayein.',
              ),
              choices: [addBlock],
              icon: Icons.stacked_bar_chart_rounded,
              answer: (_, _, _) =>
                  (type: 'tap', payload: {'action': 'rebuild'}, finish: false),
            ),
          ]
        : [
            for (final (index, level) in levels.indexed)
              Step(
                id: 'round-$index',
                prompt: copy(
                  'Which base gives the blocks the most room?',
                  'کس بنیاد پر بلاک رکھنے کی سب سے زیادہ جگہ ہے؟',
                  'Kis bunyaad par block rakhnay ki sab se zyada jagah hai?',
                ),
                scene: level.label,
                choices: List.generate(
                  3,
                  (i) => towerActions[(i + index + round) % 3],
                ),
                icon: Icons.stacked_bar_chart_rounded,
                answer: (picks, _, _) => response({
                  'phase': 'round',
                  'level': level.value,
                  'success': picks.single == 'wide',
                }),
              ),
            for (var index = 0; index < 2; index++)
              _towerDoor(levels, round, index),
          ],
  );
}

Step _towerDoor(List<Choice> levels, int round, int index) {
  final choices = List.generate(3, (i) => levels[(i + round + index) % 3]);
  return Step(
    id: 'door-$index',
    prompt: copy(
      'Pick the door you would like to try next.',
      'وہ دروازہ چنیں جسے آپ اگلی بار آزمانا چاہیں۔',
      'Woh darwaza chunein jisay aap agli baar aazmana chahein.',
    ),
    choices: choices,
    icon: Icons.door_front_door_rounded,
    answer: (picks, _, _) => response({
      'phase': 'choice',
      'choice_point': round * 2 + index + 1,
      'chosen_level': picks.single,
      'door_position':
          choices.indexWhere((choice) => choice.value == picks.single) + 1,
    }),
  );
}

final socialScenes = [
  (
    copy(
      'A friend bumps your tower and the blocks fall.',
      'ایک دوست سے آپ کا ٹاور گر جاتا ہے۔',
      'Aik dost se aap ka tower gir jata hai.',
    ),
    'accidental_bump',
    Icons.view_comfy_rounded,
  ),
  (
    copy(
      'Two children want to play with the same ball.',
      'دو بچے ایک ہی گیند سے کھیلنا چاہتے ہیں۔',
      'Do bachay aik hi gaind se khelna chahtay hain.',
    ),
    'shared_toy',
    Icons.sports_soccer_rounded,
  ),
  (
    copy(
      'A new child is sitting alone at lunch.',
      'دوپہر کے کھانے پر ایک نیا بچہ اکیلا بیٹھا ہے۔',
      'Dopahar ke khanay par aik naya bacha akela baitha hai.',
    ),
    'joining_in',
    Icons.lunch_dining_rounded,
  ),
  (
    copy(
      'You cannot reach the book you want.',
      'آپ کی پسند کی کتاب پہنچ سے باہر ہے۔',
      'Aap ki pasand ki kitaab pohanch se bahar hai.',
    ),
    'asking_for_help',
    Icons.menu_book_rounded,
  ),
  (
    copy(
      'A friend needs space after a noisy game.',
      'شور والے کھیل کے بعد ایک دوست کچھ دیر اکیلا رہنا چاہتا ہے۔',
      'Shor walay khel ke baad aik dost kuch dair akela rehna chahta hai.',
    ),
    'respecting_space',
    Icons.waves_rounded,
  ),
  (
    copy(
      'Two friends picked different games.',
      'دو دوستوں نے الگ کھیل چنے ہیں۔',
      'Do doston ne alag khel chunay hain.',
    ),
    'different_choices',
    Icons.extension_rounded,
  ),
];

Lesson socialLesson() {
  final choices = [
    Choice(
      copy('Talk it through', 'بات کریں', 'Baat karein'),
      'assertive_prosocial',
      icon: Icons.chat_bubble_outline_rounded,
    ),
    Choice(
      copy('Ask a grown-up', 'کسی بڑے سے پوچھیں', 'Kisi baray se poochein'),
      'help_seeking',
      icon: Icons.pan_tool_alt_rounded,
    ),
    Choice(
      copy('Take a break', 'وقفہ لیں', 'Waqfa lein'),
      'withdraw',
      icon: Icons.pause_circle_outline_rounded,
    ),
  ];
  return (
    instructions: copy(
      'Think about each scene. Choose what you might do. More than one choice can make sense.',
      'ہر منظر کے بارے میں سوچیں اور بتائیں کہ آپ کیا کریں گے۔ ایک سے زیادہ جواب مناسب ہو سکتے ہیں۔',
      'Har manzar ke baare mein sochein aur batayein ke aap kya karein ge. Aik se zyada jawab munasib ho saktay hain.',
    ),
    art: ActivityArt.words,
    icon: Icons.groups_rounded,
    steps: [
      for (final (i, scene) in socialScenes.indexed)
        Step(
          id: scene.$2,
          scene: scene.$1,
          icon: scene.$3,
          prompt: copy(
            'What would you do?',
            'آپ کیا کریں گے؟',
            'Aap kya karein ge?',
          ),
          choices: List.generate(3, (j) => choices[(j + i) % 3]),
          answer: (picks, _, _) => response({
            'scene_id': 'local-${scene.$2}',
            'context_type': scene.$2,
            'chosen_function': picks.single,
          }),
        ),
    ],
  );
}

final aboutPairs = [
  (
    copy('Try the new puzzle', 'نئی پہیلی آزماؤں', 'Nayi paheli aazmaoon'),
    copy(
      'Choose a puzzle I know',
      'جانی پہچانی پہیلی چنوں',
      'Jaani pehchaani paheli chunoon',
    ),
    Icons.extension_rounded,
    Icons.bookmark_rounded,
  ),
  (
    copy('Watch someone first', 'پہلے کسی کو دیکھوں', 'Pehle kisi ko dekhoon'),
    copy('Take the first turn', 'پہلی باری لوں', 'Pehli baari loon'),
    Icons.visibility_rounded,
    Icons.play_arrow_rounded,
  ),
  (
    copy('Share my drawing', 'اپنی تصویر دکھاؤں', 'Apni tasveer dikhaoon'),
    copy(
      'Keep my drawing for now',
      'اپنی تصویر ابھی اپنے پاس رکھوں',
      'Apni tasveer abhi apne paas rakhoon',
    ),
    Icons.collections_rounded,
    Icons.folder_rounded,
  ),
  (
    copy('Get a little help', 'تھوڑی مدد لوں', 'Thori madad loon'),
    copy(
      'Try another way myself',
      'خود دوسرا طریقہ آزماؤں',
      'Khud doosra tareeqa aazmaoon',
    ),
    Icons.handshake_rounded,
    Icons.alt_route_rounded,
  ),
  (
    copy('Keep building', 'بناتا رہوں', 'Banata rahoon'),
    copy(
      'Rest and come back',
      'آرام کے بعد واپس آؤں',
      'Aaraam ke baad wapas aaoon',
    ),
    Icons.add_box_rounded,
    Icons.weekend_rounded,
  ),
  (
    copy('Play on my own first', 'پہلے اکیلا کھیلوں', 'Pehle akela kheloon'),
    copy(
      'Ask a friend to join',
      'دوست کو ساتھ کھیلنے کو کہوں',
      'Dost ko saath khelnay ko kahoon',
    ),
    Icons.person_rounded,
    Icons.people_rounded,
  ),
];

Lesson aboutLesson() => (
  instructions: copy(
    'Choose what you would prefer today. Either choice is okay.',
    'چنیں کہ آج آپ کیا کرنا پسند کریں گے۔ دونوں انتخاب درست ہیں۔',
    'Chunein ke aaj aap kya karna pasand karein ge. Dono intekhab theek hain.',
  ),
  art: ActivityArt.words,
  icon: Icons.favorite_rounded,
  steps: [
    for (final (i, pair) in aboutPairs.indexed)
      Step(
        id: 'about-$i',
        prompt: copy(
          'Which feels like you?',
          'آپ کے لیے کون سا انتخاب بہتر لگتا ہے؟',
          'Aap ke liye kaun sa intekhab behtar lagta hai?',
        ),
        choices: [
          Choice(pair.$1, 'a', icon: pair.$3),
          Choice(pair.$2, 'b', icon: pair.$4),
        ],
        answer: (picks, _, _) =>
            response({'item_id': 'local-about-$i', 'choice': picks.single}),
      ),
  ],
);

typedef Probe = ({Question item, String level, String prior});
Step _probe(String id, Probe probe, {IconData? icon}) => Step(
  id: id,
  prompt: probe.item.text,
  icon: icon,
  choices: numberedChoices(probe.item.options),
  answer: (picks, _, _) {
    final passed = picks.single == '${probe.item.correct}';
    return response({
      'phase': 'decoding_probe',
      'level': passed ? probe.level : probe.prior,
    }, finish: !passed);
  },
);

Lesson readingLesson() {
  final passage = copy(
    'Aman put three seeds in a pot. She put the pot near the window and watered it. A week later, a green leaf appeared.',
    'امن نے گملے میں تین بیج بوئے۔ اس نے گملا کھڑکی کے پاس رکھا اور پانی دیا۔ ایک ہفتے بعد ایک سبز پتہ نکلا۔',
    'Aman ne gamlay mein teen beej boye. Us ne gamla khirki ke paas rakha aur pani diya. Aik haftay baad aik sabz patta nikla.',
  );
  final questions = [
    question(
      copy(
        'Where did Aman put the pot?',
        'امن نے گملا کہاں رکھا؟',
        'Aman ne gamla kahan rakha?',
      ),
      [
        copy('Near a door', 'دروازے کے پاس', 'Darwazay ke paas'),
        copy('Near the window', 'کھڑکی کے پاس', 'Khirki ke paas'),
        copy('Under the bed', 'بستر کے نیچے', 'Bistar ke neechay'),
      ],
      1,
    ),
    question(
      copy(
        'What came out after a week?',
        'ایک ہفتے بعد کیا نکلا؟',
        'Aik haftay baad kya nikla?',
      ),
      [
        copy('A green leaf', 'سبز پتہ', 'Sabz patta'),
        copy('A yellow flower', 'پیلا پھول', 'Peela phool'),
        copy('A red apple', 'سرخ سیب', 'Surkh saib'),
      ],
      0,
    ),
    question(
      copy(
        'How many seeds did Aman plant?',
        'امن نے کتنے بیج بوئے؟',
        'Aman ne kitnay beej boye?',
      ),
      [
        copy('One', 'ایک', 'Aik'),
        copy('Two', 'دو', 'Do'),
        copy('Three', 'تین', 'Teen'),
      ],
      2,
    ),
  ];
  return (
    instructions: copy(
      'Start with a letter, a word, and a sentence. Then read a short story if it is your next step.',
      'پہلے ایک حرف، ایک لفظ اور ایک جملہ پڑھیں۔ اگر اگلا مرحلہ آئے تو ایک مختصر کہانی پڑھیں۔',
      'Pehle aik harf, aik lafz aur aik jumla parhein. Agar agla marhala aaye to aik mukhtasar kahani parhein.',
    ),
    art: ActivityArt.words,
    icon: Icons.menu_book_rounded,
    steps: [
      _probe('letters', (
        level: 'letter',
        prior: 'none',
        item: question(
          copy('Find the letter M.', 'حرف ب ڈھونڈیں۔', 'Harf M dhoondein.'),
          [copy('N', 'ت', 'N'), copy('M', 'ب', 'M'), copy('P', 'ج', 'P')],
          1,
        ),
      )),
      _probe('words', (
        level: 'word',
        prior: 'letter',
        item: question(
          copy(
            'Which word matches the picture?',
            'کون سا لفظ تصویر سے ملتا ہے؟',
            'Kaunsa lafz tasveer se milta hai?',
          ),
          [
            copy('sun', 'سورج', 'sooraj'),
            copy('sit', 'سبز', 'sabz'),
            copy('sea', 'سمندر', 'samandar'),
          ],
          0,
        ),
      ), icon: Icons.wb_sunny_rounded),
      _probe('sentences', (
        level: 'sentence',
        prior: 'word',
        item: question(
          copy(
            'Read “The red ball is under the chair.” Where is it?',
            'پڑھیں: «لال گیند کرسی کے نیچے ہے۔» گیند کہاں ہے؟',
            'Parhein: “Laal gaind kursi ke neechay hai.” Gaind kahan hai?',
          ),
          [
            copy('On the chair', 'کرسی پر', 'Kursi par'),
            copy('In a bag', 'تھیلے میں', 'Thailay mein'),
            copy('Under the chair', 'کرسی کے نیچے', 'Kursi ke neechay'),
          ],
          2,
        ),
      )),
      for (final (index, item) in questions.indexed)
        Step(
          id: 'reading-$index',
          prompt: item.text,
          scene: passage,
          choices: numberedChoices(item.options),
          answer: (picks, ms, _) => response({
            'phase': 'passage',
            'correct': picks.single == '${item.correct}',
            'time_on_task_ms': ms,
          }),
        ),
    ],
  );
}
