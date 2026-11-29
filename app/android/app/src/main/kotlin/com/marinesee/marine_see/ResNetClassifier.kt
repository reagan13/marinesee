package com.marinesee.marine_see

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ColorSpace
import androidx.exifinterface.media.ExifInterface
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.nio.FloatBuffer
import kotlin.math.exp

internal class ResNetClassifier(context: Context) : AutoCloseable {
    private val assets = context.assets
    private val contract = JSONObject(
        assets.open("resnet/contract.json").bufferedReader().use { it.readText() }
    )
    private val size = contract.getInt("size")
    private val mean = FloatArray(3) { contract.getJSONArray("mean").getDouble(it).toFloat() }
    private val std = FloatArray(3) { contract.getJSONArray("std").getDouble(it).toFloat() }
    private val slugs = contract.getJSONArray("slugs")
    private val environment = OrtEnvironment.getEnvironment()
    private val session = OrtSession.SessionOptions().use { options ->
        options.setIntraOpNumThreads(2)
        environment.createSession(assets.open("resnet/resnet18.onnx").use { it.readBytes() }, options)
    }

    fun identify(bytes: ByteArray): Map<String, Any> {
        val orientation = ExifInterface(ByteArrayInputStream(bytes))
            .getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)
        val bitmap = decodeBitmap(bytes)
        val image = try {
            val pixels = IntArray(bitmap.width * bitmap.height)
            bitmap.getPixels(pixels, 0, bitmap.width, 0, 0, bitmap.width, bitmap.height)
            ResNetImage.tensor(pixels, bitmap.width, bitmap.height, size, mean, std, orientation)
        } finally {
            bitmap.recycle()
        }
        val shape = longArrayOf(1, 3, size.toLong(), size.toLong())
        OnnxTensor.createTensor(environment, FloatBuffer.wrap(image), shape).use { tensor ->
            session.run(mapOf(contract.getString("input") to tensor)).use { result ->
                val scores = (result.get(0).value as Array<*>).single() as FloatArray
                require(scores.size == slugs.length() && scores.all { it.isFinite() })
                val best = scores.indices.maxBy { scores[it] }
                val confidence = 1.0 / scores.sumOf { exp(it.toDouble() - scores[best]) }
                return mapOf("slug" to slugs.getString(best), "confidence" to confidence)
            }
        }
    }

    private fun decodeBitmap(bytes: ByteArray): Bitmap {
        val options = BitmapFactory.Options().apply {
            inJustDecodeBounds = true
            inPreferredConfig = Bitmap.Config.ARGB_8888
            inPreferredColorSpace = ColorSpace.get(ColorSpace.Named.SRGB)
            inPremultiplied = false
        }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)
        require(options.outWidth > 0 && options.outHeight > 0)
        require(options.outWidth.toLong() * options.outHeight <= 25_000_000)
        options.inJustDecodeBounds = false
        return requireNotNull(BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options))
    }

    override fun close() = session.close()
}
