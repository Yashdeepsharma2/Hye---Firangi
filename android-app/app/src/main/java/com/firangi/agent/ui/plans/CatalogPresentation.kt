package com.firangi.agent.ui.plans

import com.firangi.agent.automation.safeUnicode
import org.json.JSONArray
import org.json.JSONObject

/** Treat server output as untrusted display data, not an entitlement or payment instruction. */
internal data class CatalogPlan(val id: String, val name: String, val priceRupees: Long)

internal object CatalogPresentation {
    private val idPattern = Regex("^[A-Za-z0-9_-]{1,80}$")

    fun parse(body: JSONObject?): List<CatalogPlan>? {
        if (body == null || body.opt("purchase_available") != false || body.opt("quota_enforced") != false) return null
        val entries = body.opt("plans") as? JSONArray ?: return null
        if (entries.length() > 50) return null
        val result = ArrayList<CatalogPlan>(entries.length())
        val seen = mutableSetOf<String>()
        for (index in 0 until entries.length()) {
            val item = entries.opt(index) as? JSONObject ?: return null
            val id = item.opt("plan_id") as? String ?: return null
            val name = item.opt("name") as? String ?: return null
            val price = when (val number = item.opt("price_inr")) {
                is Int -> number.toLong()
                is Long -> number
                else -> return null
            }
            if (!idPattern.matches(id) || id.equals("owner", ignoreCase = true) || !seen.add(id) || name.isBlank() || name.length > 200 ||
                name.codePointCount(0, name.length) > 100 || !safeUnicode(name, allowWhitespace = false) ||
                price !in 0L..1_000_000_000L || item.opt("billing_interval") != "month") return null
            result.add(CatalogPlan(id, name, price))
        }
        return result.toList()
    }
}
