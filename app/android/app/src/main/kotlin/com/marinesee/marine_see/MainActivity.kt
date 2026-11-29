package com.marinesee.marine_see

import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.util.concurrent.Executors

class MainActivity : FlutterActivity() {
    private val inference = Executors.newSingleThreadExecutor()
    private var classifier: ResNetClassifier? = null
    private var channel: MethodChannel? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        channel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "marinesee/resnet")
        channel?.setMethodCallHandler { call, result ->
            val bytes = call.arguments as? ByteArray
            when {
                call.method != "identify" -> result.notImplemented()
                bytes == null || bytes.isEmpty() -> result.error("bad_image", "No image selected.", null)
                else -> inference.execute {
                    try {
                        val model = classifier ?: ResNetClassifier(applicationContext).also { classifier = it }
                        val prediction = model.identify(bytes)
                        runOnUiThread { result.success(prediction) }
                    } catch (error: Exception) {
                        android.util.Log.w("MarineSee", "On-device identification failed", error)
                        runOnUiThread { result.error("identify_failed", "Identification could not read this photo.", null) }
                    }
                }
            }
        }
    }

    override fun cleanUpFlutterEngine(flutterEngine: FlutterEngine) {
        channel?.setMethodCallHandler(null)
        channel = null
        inference.execute {
            classifier?.close()
            classifier = null
        }
        super.cleanUpFlutterEngine(flutterEngine)
    }

    override fun onDestroy() {
        super.onDestroy()
        inference.shutdown()
    }
}
