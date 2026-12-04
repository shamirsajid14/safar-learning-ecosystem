package org.mediatiz.safar.safar

import android.media.MediaPlayer
import io.flutter.FlutterInjector
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private var wordPlayer: MediaPlayer? = null
    private var wordResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "safar/word_audio")
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "play" -> {
                        val path = call.arguments as String
                        val asset = FlutterInjector.instance().flutterLoader().getLookupKeyForAsset(path)
                        playWord(asset, result)
                    }
                    "stop" -> {
                        finishWord()
                        result.success(null)
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun playWord(asset: String, result: MethodChannel.Result) {
        finishWord()
        wordResult = result
        try {
            val player = MediaPlayer()
            wordPlayer = player
            assets.openFd(asset).use { file ->
                player.setDataSource(file.fileDescriptor, file.startOffset, file.length)
            }
            player.setOnCompletionListener { finishWord() }
            player.setOnErrorListener { _, _, _ ->
                finishWord("Audio unavailable")
                true
            }
            player.setOnPreparedListener { it.start() }
            player.prepareAsync()
        } catch (error: Exception) {
            finishWord("Audio unavailable")
        }
    }

    private fun finishWord(error: String? = null) {
        wordPlayer?.release()
        wordPlayer = null
        val result = wordResult
        wordResult = null
        if (error == null) result?.success(null) else result?.error("audio", error, null)
    }

    override fun onDestroy() {
        finishWord()
        super.onDestroy()
    }
}
