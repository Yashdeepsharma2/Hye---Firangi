package com.firangi.agent.overlay

enum class PreviewLanguage(val label: String) { ENGLISH("English"), HINDI("हिंदी"), HINGLISH("Hinglish");
    fun next(): PreviewLanguage = entries[(ordinal + 1) % entries.size]
}

/** These are preview labels, not signals from a live assistant. */
fun previewStatus(state: AvatarState, language: PreviewLanguage): String = when (language) {
    PreviewLanguage.ENGLISH -> "Preview: " + when (state) {
        AvatarState.SLEEPING -> "idle"; AvatarState.LISTENING -> "listening"; AvatarState.THINKING -> "thinking"
        AvatarState.WORKING -> "working"; AvatarState.WAITING_OTP -> "waiting for OTP"; AvatarState.CONFIRM -> "confirmation needed"
        AvatarState.DONE -> "done"; AvatarState.ERROR -> "error"
    }
    PreviewLanguage.HINDI -> "पूर्वावलोकन: " + when (state) {
        AvatarState.SLEEPING -> "निष्क्रिय"; AvatarState.LISTENING -> "सुन रहा है"; AvatarState.THINKING -> "सोच रहा है"
        AvatarState.WORKING -> "काम कर रहा है"; AvatarState.WAITING_OTP -> "ओटीपी की प्रतीक्षा"; AvatarState.CONFIRM -> "पुष्टि चाहिए"
        AvatarState.DONE -> "पूरा हुआ"; AvatarState.ERROR -> "त्रुटि"
    }
    PreviewLanguage.HINGLISH -> "Preview: " + when (state) {
        AvatarState.SLEEPING -> "aaram mode"; AvatarState.LISTENING -> "sun raha hai"; AvatarState.THINKING -> "soch raha hai"
        AvatarState.WORKING -> "kaam chal raha hai"; AvatarState.WAITING_OTP -> "OTP ka intezaar"; AvatarState.CONFIRM -> "confirmation chahiye"
        AvatarState.DONE -> "ho gaya"; AvatarState.ERROR -> "kuch galat hua"
    }
}
