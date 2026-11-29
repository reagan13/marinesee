package com.marinesee.marine_see

import kotlin.math.abs
import kotlin.math.max

// Separable, antialiased bilinear resize with 8-bit RGB rounding at each pass.
internal object ResNetImage {
    private const val precision = 1 shl 22

    private class Weights(val start: Int, val values: IntArray)

    private fun weights(source: Int, target: Int): List<Weights> {
        val scale = source.toDouble() / target
        val radius = max(1.0, scale)
        val inverseRadius = 1.0 / radius
        return List(target) { index ->
            val center = (index + 0.5) * scale
            val start = (center - radius + 0.5).toInt().coerceAtLeast(0)
            val end = (center + radius + 0.5).toInt().coerceAtMost(source)
            val raw = DoubleArray(end - start) { offset ->
                max(0.0, 1.0 - abs((offset + start - center + 0.5) * inverseRadius))
            }
            val total = raw.sum()
            Weights(start, IntArray(raw.size) { (raw[it] / total * precision + 0.5).toInt() })
        }
    }

    private fun blend(pixels: IntArray, offset: Int, stride: Int, table: Weights): Int {
        var red = precision / 2
        var green = red
        var blue = red
        for (index in table.values.indices) {
            val weight = table.values[index]
            val pixel = pixels[offset + (table.start + index) * stride]
            red += ((pixel shr 16) and 255) * weight
            green += ((pixel shr 8) and 255) * weight
            blue += (pixel and 255) * weight
        }
        return ((red / precision).coerceIn(0, 255) shl 16) or
            ((green / precision).coerceIn(0, 255) shl 8) or (blue / precision).coerceIn(0, 255)
    }

    fun tensor(pixels: IntArray, width: Int, height: Int, size: Int,
               mean: FloatArray, std: FloatArray, orientation: Int): FloatArray {
        val swapAxes = orientation in 5..8
        val orientedWidth = if (swapAxes) height else width
        val orientedHeight = if (swapAxes) width else height
        // Match Pillow's pass order because it rounds to 8-bit between passes.
        val verticalFirst = orientedHeight > size &&
            orientedHeight - size > 2 * (orientedWidth - size)
        val firstLength = if (verticalFirst) orientedHeight else orientedWidth
        val secondLength = if (verticalFirst) orientedWidth else orientedHeight
        val firstWeights = weights(firstLength, size)
        val secondWeights = weights(secondLength, size)
        val row = IntArray(firstLength)
        val rows = IntArray(secondLength * size)
        for (line in 0 until secondLength) {
            for (offset in 0 until firstLength) {
                val x = if (verticalFirst) line else offset
                val y = if (verticalFirst) offset else line
                val sourceIndex = when (orientation) {
                    2 -> y * width + width - 1 - x
                    3 -> (height - 1 - y) * width + width - 1 - x
                    4 -> (height - 1 - y) * width + x
                    5 -> x * width + y
                    6 -> (height - 1 - x) * width + y
                    7 -> (height - 1 - x) * width + width - 1 - y
                    8 -> x * width + width - 1 - y
                    else -> y * width + x
                }
                row[offset] = pixels[sourceIndex]
            }
            for (offset in 0 until size) {
                rows[line * size + offset] = blend(row, 0, 1, firstWeights[offset])
            }
        }
        val plane = size * size
        val output = FloatArray(3 * plane)
        for (index in 0 until plane) {
            val x = index % size
            val y = index / size
            val first = if (verticalFirst) y else x
            val second = if (verticalFirst) x else y
            val rgb = blend(rows, first, size, secondWeights[second])
            for (channel in 0..2) {
                val value = (rgb shr (16 - 8 * channel)) and 255
                output[channel * plane + index] = (value / 255f - mean[channel]) / std[channel]
            }
        }
        return output
    }
}
