import 'package:flutter/services.dart';

const _channel = MethodChannel('safar/word_audio');

Future<void> playWord(String word) =>
    _channel.invokeMethod<void>('play', 'assets/which_word/$word.wav');

Future<void> stopWord() => _channel.invokeMethod<void>('stop');
