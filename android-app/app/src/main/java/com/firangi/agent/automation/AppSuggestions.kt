package com.firangi.agent.automation

import java.text.Normalizer
import java.util.Locale

/** User-supplied synthetic labels only. No PackageManager query or package launch. */
data class AppCandidate(val packageName: String, val label: String) {
    override fun toString(): String = "AppCandidate(packageName=$packageName, label=<redacted>)"
}
data class AppSuggestion(val packageName: String, val distance: Int)

object AppSuggestions {
    private val packagePattern = Regex("^[A-Za-z][A-Za-z0-9_]*(?:\\.[A-Za-z][A-Za-z0-9_]*)+$")

    /** Every suggestion, including exact matches, requires independent user review. */
    fun suggest(query: String, candidates: List<AppCandidate>): List<AppSuggestion> {
        if (candidates.size > 50) return emptyList()
        val input = try { candidates.toList() } catch (_: RuntimeException) { return emptyList() }
        if (input.size > 50 || input.map { it.packageName }.toSet().size != input.size) return emptyList()
        val needle = normalized(query) ?: return emptyList()
        val accepted = ArrayList<AppSuggestion>()
        for (candidate in input) {
            if (candidate.packageName.length > 200 || !packagePattern.matches(candidate.packageName)) return emptyList()
            val label = normalized(candidate.label) ?: return emptyList()
            val distance = distance(needle, label)
            val maximum = when (minOf(needle.size, label.size)) { in 0..3 -> 0; in 4..6 -> 1; else -> 2 }
            if (distance <= maximum) accepted.add(AppSuggestion(candidate.packageName, distance))
        }
        return accepted.sortedWith(compareBy<AppSuggestion> { it.distance }.thenBy { it.packageName }).take(5)
    }

    private fun normalized(value: String): IntArray? {
        if (value.length > 128 || !safeUnicode(value, allowWhitespace = false)) return null
        val result = Normalizer.normalize(value.trim(), Normalizer.Form.NFKC).lowercase(Locale.ROOT)
        if (result.isEmpty() || result.length > 128 || !safeUnicode(result, allowWhitespace = false)) return null
        val points = ArrayList<Int>()
        var index = 0
        while (index < result.length) {
            val point = Character.codePointAt(result, index)
            points.add(point)
            if (points.size > 64) return null
            index += Character.charCount(point)
        }
        return points.toIntArray()
    }

    private fun distance(a: IntArray, b: IntArray): Int {
        if (kotlin.math.abs(a.size - b.size) > 2) return 3
        var previous = IntArray(b.size + 1) { it }
        for (i in a.indices) {
            val current = IntArray(b.size + 1)
            current[0] = i + 1
            for (j in b.indices) {
                val replace = previous[j] + if (a[i] == b[j]) 0 else 1
                current[j + 1] = minOf(previous[j + 1] + 1, current[j] + 1, replace)
            }
            previous = current
        }
        return previous[b.size]
    }
}
