package com.firangi.agent.ui.math

import java.math.BigDecimal

enum class MathOperation(val label: String, val labelHi: String) {
    ARITHMETIC("Arithmetic", "अंकगणित"), LINEAR("Linear", "रैखिक समीकरण"),
    PERCENTAGE("Percentage", "प्रतिशत"), GST("GST", "जीएसटी"), EMI("EMI", "ईएमआई")
}

/** Form helper only. Input still travels to the backend and may be sensitive. */
object MathForm {
    private val number = Regex("(?:0|[1-9][0-9]{0,11})(?:\\.[0-9]{1,6})?")
    private val signedNumber = Regex("[+-]?(?:0|[1-9][0-9]{0,11})(?:\\.[0-9]{1,6})?")
    private val expression = Regex("[0-9+\\-*/(). \\t]+")

    // Presentation convenience only: the server remains authoritative.
    private fun validAmount(value: String, positive: Boolean = false): Boolean {
        if (!number.matches(value) || value.substringAfter('.', "").length > 2) return false
        val decimal = BigDecimal(value)
        return decimal <= BigDecimal("1000000000") && (!positive || decimal > BigDecimal.ZERO)
    }

    private fun validRate(value: String): Boolean =
        number.matches(value) && BigDecimal(value) <= BigDecimal("100")

    fun build(operation: MathOperation, language: String, first: String, second: String = "", third: String = "",
              inclusive: Boolean = false): Map<String, Any>? {
        if (language !in setOf("en", "hi")) return null
        val firstValue = first.trim()
        val secondValue = second.trim()
        val thirdValue = third.trim()
        val fields: Map<String, Any> = when (operation) {
            MathOperation.ARITHMETIC -> {
                if (firstValue.isEmpty() || firstValue.length > 160 || !expression.matches(firstValue)) return null
                mapOf("kind" to "arithmetic", "expression" to firstValue)
            }
            MathOperation.LINEAR -> {
                if (!signedNumber.matches(firstValue) || !signedNumber.matches(secondValue) || !signedNumber.matches(thirdValue)) return null
                mapOf("kind" to "linear", "a" to firstValue, "b" to secondValue, "c" to thirdValue)
            }
            MathOperation.PERCENTAGE -> {
                if (!number.matches(firstValue) || !number.matches(secondValue) || BigDecimal(secondValue).compareTo(BigDecimal.ZERO) == 0) return null
                mapOf("kind" to "percentage", "part" to firstValue, "whole" to secondValue)
            }
            MathOperation.GST -> {
                if (!validAmount(firstValue) || !validRate(secondValue)) return null
                mapOf("kind" to "gst", "amount" to firstValue, "rate_percent" to secondValue, "inclusive" to inclusive)
            }
            MathOperation.EMI -> {
                if (!validAmount(firstValue, positive = true) || !validRate(secondValue) ||
                    !Regex("[0-9]{1,3}").matches(thirdValue)) return null
                val months = thirdValue.toIntOrNull() ?: return null
                if (months !in 1..360) return null
                mapOf("kind" to "emi", "principal" to firstValue, "annual_rate_percent" to secondValue, "months" to months)
            }
        }
        return fields + ("language" to language)
    }
}
