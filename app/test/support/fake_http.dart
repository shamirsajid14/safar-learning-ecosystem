import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

/// What a fake route returns: a status and a JSON body, or a connection failure.
class FakeResponse {
  const FakeResponse(this.status, [this.body = const {}]);
  const FakeResponse.offline() : status = -1, body = const {};

  final int status;
  final Object body;
}

class RecordedRequest {
  RecordedRequest(
    this.method,
    this.path,
    this.headers,
    this.data, [
    this.query = const {},
  ]);

  final String method;
  final String path;
  final Map<String, dynamic> headers;
  final Object? data;
  final Map<String, dynamic> query;
}

/// A Dio adapter that answers from in-memory routes, so the API client and screens are
/// tested without a network.
class FakeHttpAdapter implements HttpClientAdapter {
  final requests = <RecordedRequest>[];

  /// Answer every request after this long (real time), so concurrent calls overlap.
  Duration latency = Duration.zero;
  final _routes = <String, FakeResponse Function(RecordedRequest)>{};

  void on(
    String method,
    String path,
    FakeResponse Function(RecordedRequest) h,
  ) {
    _routes['$method $path'] = h;
  }

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    final request = RecordedRequest(
      options.method,
      options.path,
      Map<String, dynamic>.from(options.headers),
      options.data,
      Map<String, dynamic>.from(options.queryParameters),
    );
    requests.add(request);
    if (latency > Duration.zero) await Future<void>.delayed(latency);
    final handler = _routes['${options.method} ${options.path}'];
    final response = handler == null
        ? const FakeResponse(404, {'detail': 'Not Found'})
        : handler(request);
    if (response.status < 0) {
      throw DioException.connectionError(
        requestOptions: options,
        reason: 'offline (fake)',
      );
    }
    return ResponseBody.fromString(
      jsonEncode(response.body),
      response.status,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}
