package de.tafa.devicebridge;

/** Follow-ups require HA's invitation and a local per-tablet opt-in. */
final class FollowupPolicy {
    static final String LOCAL_LIMIT = "local_followup_limit";
    // HA decides whether an answer is needed; this only bounds invited turns.
    // An explicitly saved 0 keeps the microphone in wakeword-only mode.
    static final int DEFAULT_LOCAL_LIMIT = 3;
    private FollowupPolicy() {}

    static int localLimit(int configured) {
        if(configured==-1)return -1;
        return Math.max(0,Math.min(100,configured));
    }
    static int effectiveLimit(int local,int remote) {
        // Explicit central Home Assistant choice is authoritative. -1 is the
        // backwards-compatible fallback to the local tablet preference.
        if(remote>=0)return Math.min(100,remote);
        return localLimit(local);
    }
    static final String LOCAL_TIMEOUT_MS="local_followup_timeout_ms";
    static final int DEFAULT_TIMEOUT_MS=6000;
    static int timeoutMs(int configured){
        return Math.max(2000,Math.min(6000,configured));
    }
    static boolean shouldContinue(boolean answered,boolean invited,int completedFollowups,int limit){
        return answered&&invited&&completedFollowups>=0&&
            (limit==-1||completedFollowups<localLimit(limit));
    }
}
