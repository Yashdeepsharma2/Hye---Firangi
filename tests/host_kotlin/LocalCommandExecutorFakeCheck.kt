import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.provider.AlarmClock
import android.provider.Settings
import com.firangi.agent.voice.LocalCommandExecutor
import com.firangi.agent.voice.LocalCommands
import com.firangi.agent.core.safety.StopRegistry

private class FakeContext : Context() {
    var started: Intent? = null
    var battery: Intent? = null
    var error: RuntimeException? = null
    override fun registerReceiver(receiver: Any?, filter: IntentFilter): Intent? = battery
    override fun startActivity(intent: Intent) {
        error?.let { throw it }
        started = intent
    }
}
fun main() {
    val context = FakeContext()
    for (minutes in listOf(1, 2, 60)) {
        val unit = if (minutes == 1) "minute" else "minutes"
        val proposal = LocalCommands.parse("timer $minutes $unit")!!
        val result = LocalCommandExecutor.execute(context, proposal)
        val intent = context.started!!
        check(intent.action == AlarmClock.ACTION_SET_TIMER)
        check(intent.extras[AlarmClock.EXTRA_LENGTH] == minutes * 60)
        check(intent.extras[AlarmClock.EXTRA_SKIP_UI] == false)
        check(result.contains("$minutes-minute"))
    }
    context.started = null
    check(LocalCommands.parse("timer 61 minutes") == null && context.started == null)
    LocalCommandExecutor.execute(context, LocalCommands.parse("wifi settings")!!)
    check(context.started?.action == Settings.ACTION_WIFI_SETTINGS)
    val settings = listOf(
        "accessibility settings" to Settings.ACTION_ACCESSIBILITY_SETTINGS,
        "location settings" to Settings.ACTION_LOCATION_SOURCE_SETTINGS,
        "airplane mode settings" to Settings.ACTION_AIRPLANE_MODE_SETTINGS,
        "device settings" to Settings.ACTION_SETTINGS
    )
    settings.forEach { (phrase, action) ->
        context.started = null
        val result = LocalCommandExecutor.execute(context, LocalCommands.parse(phrase)!!)
        check(context.started?.action == action)
        check(context.started?.extras?.isEmpty() == true)
        check(result.contains("system app controls"))
    }
    context.started = null
    LocalCommandExecutor.execute(context, LocalCommands.parse("notification settings")!!)
    check(context.started?.action == Settings.ACTION_APP_NOTIFICATION_SETTINGS)
    check(context.started?.extras == mapOf(Settings.EXTRA_APP_PACKAGE to context.packageName))
    for ((phrase, category) in listOf("open calculator" to Intent.CATEGORY_APP_CALCULATOR,
                                      "कैलेंडर खोलो" to Intent.CATEGORY_APP_CALENDAR)) {
        context.started = null
        LocalCommandExecutor.execute(context, LocalCommands.parse(phrase)!!)
        check(context.started?.action == Intent.ACTION_MAIN)
        check(context.started?.categories == setOf(category))
        check(context.started?.extras?.isEmpty() == true)
    }
    check(LocalCommands.parse("open calculator now") == null)
    context.started = null
    val beforeStop = StopRegistry.global.snapshot()
    StopRegistry.global.stop()
    check(LocalCommandExecutor.execute(context, LocalCommands.parse("wifi settings")!!, expectedEpoch = beforeStop) == "Action cancelled; review it again.")
    check(context.started == null)
    context.error = ActivityNotFoundException()
    check(LocalCommandExecutor.execute(context, LocalCommands.parse("timer 1 minute")!!) == "No compatible system app is available.")
    context.error = SecurityException()
    check(LocalCommandExecutor.execute(context, LocalCommands.parse("alarms")!!) == "The system did not allow this action.")
    context.battery = Intent(Intent.ACTION_BATTERY_CHANGED).putExtra(BatteryManager.EXTRA_LEVEL, 50).putExtra(BatteryManager.EXTRA_SCALE, 100)
    check(LocalCommandExecutor.execute(context, LocalCommands.parse("battery")!!) == "Battery: 50%.")
    context.battery = Intent(Intent.ACTION_BATTERY_CHANGED).putExtra(BatteryManager.EXTRA_LEVEL, 150).putExtra(BatteryManager.EXTRA_SCALE, 100)
    check(LocalCommandExecutor.execute(context, LocalCommands.parse("battery")!!) == "Battery information unavailable.")
    println("Local command executor checks passed (fake Android API, no activity or OS behavior).")
}
