package com.firangi.agent.ui.format

/** Deterministic Indian digit grouping for integer display only, never a payment calculation. */
internal object IndianNumberFormat {
    fun integer(value: Long): String {
        // String manipulation also handles Long.MIN_VALUE without signed overflow.
        val text = value.toString()
        val negative = text.startsWith('-')
        val digits = if (negative) text.substring(1) else text
        if (digits.length <= 3) return text
        val prefix = digits.dropLast(3)
        val first = if (prefix.length % 2 == 0) 2 else 1
        return buildString {
            if (negative) append('-')
            append(prefix.substring(0, first))
            var index = first
            while (index < prefix.length) {
                append(',')
                append(prefix, index, index + 2)
                index += 2
            }
            append(',')
            append(digits.takeLast(3))
        }
    }

    /** A catalog displays whole non-negative INR only; no conversion or rounding occurs. */
    fun rupees(value: Long): String {
        require(value >= 0)
        return "₹" + integer(value)
    }
}
