package de.tafa.devicebridge;

import android.content.Context;
import android.content.SharedPreferences;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.os.BatteryManager;
import android.provider.Settings;
import org.json.JSONObject;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/** Authenticated device settings, dynamically stored in the HA integration. */
final class WakePilotSettings {
    static final String ENDPOINT="/api/tablet_assist_for_alexa/wake_devices";
    static final String[] CHOICES={"hey_jarvis","jarvis","alexa","all"};
    static final String[] DISPLAY={"Hey Jarvis","Jarvis","Alexa","Alle drei"};
    private WakePilotSettings(){}

    static final class Snapshot {
        final boolean muted;
        final String voiceMode;
        final String word;
        final String room;
        final int strictness,cooldownSeconds,holdSeconds,followupLimit,pauseMs,micGain,brightness,revision;
        final boolean screenAwake,displayControl;
        Snapshot(boolean muted,String voiceMode,String word,String room,int strictness,int cooldownSeconds,int holdSeconds,int followupLimit,
                 int pauseMs,int micGain,int brightness,boolean screenAwake,boolean displayControl,int revision){
            this.muted=muted;this.voiceMode=voiceMode;this.word=word;this.room=room;
            this.strictness=strictness;
            this.cooldownSeconds=cooldownSeconds;this.holdSeconds=holdSeconds;
            this.followupLimit=followupLimit;
            this.revision=revision;
            this.pauseMs=pauseMs;this.micGain=micGain;this.brightness=brightness;
            this.screenAwake=screenAwake;this.displayControl=displayControl;
        }
    }

    static String modeFor(String value){return "continuous".equals(value)?"continuous":"wake";}

    static String choiceFor(String text){
        for(int i=0;i<DISPLAY.length;i++)if(DISPLAY[i].equals(text))return CHOICES[i];
        return "hey_jarvis";
    }
    static String displayFor(String key){
        for(int i=0;i<CHOICES.length;i++)if(CHOICES[i].equals(key))return DISPLAY[i];
        return DISPLAY[0];
    }
    static int clamp(int v,int lo,int hi){return Math.max(lo,Math.min(hi,v));}

    private static JSONObject request(Context ctx,JSONObject body) throws Exception {
        SharedPreferences prefs=ctx.getSharedPreferences(MainActivity.PREF,0);
        String base=HaAddress.validateStored(prefs.getString("base",""),
            prefs.getString(MainActivity.HTTP_CONSENT,""));
        String secret=prefs.getString("secret","");
        if(secret.isEmpty())throw new IllegalStateException("Home Assistant token not configured");
        String token=MainActivity.decrypt(secret);
        HttpURLConnection conn=null;
        try{
            conn=(HttpURLConnection)new URL(base+ENDPOINT).openConnection();
            conn.setInstanceFollowRedirects(false);
            conn.setConnectTimeout(2500);
            conn.setReadTimeout(3200);
            conn.setRequestMethod("POST");
            conn.setRequestProperty("Authorization","Bearer "+token);
            conn.setRequestProperty("Content-Type","application/json");
            conn.setRequestProperty("Accept","application/json");
            conn.setDoOutput(true);
            byte[] data=body.toString().getBytes(StandardCharsets.UTF_8);
            conn.setFixedLengthStreamingMode(data.length);
            try(java.io.OutputStream out=conn.getOutputStream()){out.write(data);}
            int code=conn.getResponseCode();
            if(code<200||code>=300)throw new java.io.IOException("Wake devices HTTP "+code);
            try(java.io.InputStream stream=conn.getInputStream()){
                java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream();
                byte[] buf=new byte[4096];int n,total=0;
                while((n=stream.read(buf))!=-1){
                    total+=n;if(total>1024*1024)throw new java.io.IOException("Wake settings too large");
                    out.write(buf,0,n);
                }
                return new JSONObject(new String(out.toByteArray(),StandardCharsets.UTF_8));
            }
        }finally{if(conn!=null)conn.disconnect();}
    }

    private static JSONObject body(Context ctx,String action) throws Exception {
        return new JSONObject().put("action",action)
            .put("device_id",WakeDeviceIdentity.get(ctx));
    }

    static void reportApproach(Context ctx,JSONObject reading)throws Exception{
        request(ctx,body(ctx,"approach").put("reading",reading));
    }

    static synchronized void syncAudioOutput(Context ctx)throws Exception{
        SharedPreferences p=AudioOutputMode.prefs(ctx);
        String pending=p.getString(AudioOutputMode.PENDING,"");
        if(AudioOutputMode.valid(pending)){
            request(ctx,body(ctx,"configure").put("settings",new JSONObject().put(AudioOutputMode.KEY,pending)));
            if(pending.equals(p.getString(AudioOutputMode.PENDING,"")))p.edit().remove(AudioOutputMode.PENDING).apply();
        }else{
            JSONObject dev=request(ctx,body(ctx,"get")).getJSONObject("device");
            AudioOutputMode.applyRemote(ctx,dev.optString(AudioOutputMode.KEY,""));
        }
    }

    static void register(Context ctx) throws Exception {
        request(ctx,body(ctx,"register").put("room",WakeDeviceIdentity.room(ctx)));
        // If the tablet was renamed while its player was off, apply the
        // user-edited label to the existing enrollment after reconnecting.
        SharedPreferences prefs=ctx.getSharedPreferences(MainActivity.PREF,0);
        if(prefs.getBoolean("wake_room_name_pending",false)){
            String current=WakeDeviceIdentity.room(ctx);
            request(ctx,body(ctx,"configure")
                .put("settings",new JSONObject().put("room",current)));
            if(current.equals(WakeDeviceIdentity.room(ctx)))
                prefs.edit().putBoolean("wake_room_name_pending",false).apply();
        }
    }

    static Snapshot readFull(Context ctx) throws Exception {
        JSONObject dev=request(ctx,body(ctx,"get")).getJSONObject("device");
        AudioOutputMode.applyRemote(ctx,dev.optString(AudioOutputMode.KEY,""));
        Snapshot s=new Snapshot(
            dev.getBoolean("muted"),modeFor(dev.optString("voice_mode","wake")),choiceFor(dev.getString("word")),
            dev.optString("room","TAFA Tablet"),
            clamp(dev.getInt("strict"),1,3),
            clamp(dev.getInt("cooldown"),3,30),
            clamp(dev.getInt("hold"),10,90),
            clamp(dev.optInt("followup_limit",-1),-1,100),
            clamp(dev.optInt("pause_ms",1700),900,3200),
            clamp(dev.optInt("mic_gain",100),50,200),
            clamp(dev.optInt("brightness",80),1,100),
            dev.optBoolean("screen_awake",true),
            dev.optBoolean("display_control_enabled",false),
            dev.optInt("revision",0)
        );
        ctx.getSharedPreferences(MainActivity.PREF,0).edit()
            .putBoolean("wake_muted",s.muted).putString("native_voice_mode",s.voiceMode)
            .putString("wake_choice",s.word)
            .putString("wake_room_name",s.room)
            .putInt("wake_strict",s.strictness).putInt("wake_cooldown",s.cooldownSeconds)
            .putInt("wake_hold",s.holdSeconds)
            .putInt("native_followup_limit",s.followupLimit)
            .putInt("native_pause_ms",s.pauseMs).putInt("mic_gain",s.micGain)
            .putInt("display_brightness",s.brightness)
            .putBoolean("screen_awake",s.screenAwake)
            .putBoolean("display_control_enabled",s.displayControl).apply();
        applyExtraSettings(ctx,dev);
        applyDisplay(ctx);
        return s;
    }

    /** Same complete, validated HA configuration for both player and wakeword WS. */
    static void applyDeviceSettings(Context ctx,JSONObject device){
        SharedPreferences.Editor preferences=ctx.getSharedPreferences(MainActivity.PREF,0).edit();
        preferences.putBoolean("wake_muted",device.optBoolean("muted",false))
            .putString("native_voice_mode",modeFor(device.optString("voice_mode","wake")))
            .putString("wake_choice",choiceFor(device.optString("word","Hey Jarvis")))
            .putString("wake_room_name",device.optString("tablet_name",
                ctx.getSharedPreferences(MainActivity.PREF,0).getString("wake_room_name","TAFA Tablet")))
            .putInt("wake_strict",clamp(device.optInt("strict",1),1,3))
            .putInt("wake_cooldown",clamp(device.optInt("cooldown",12),3,30))
            .putInt("wake_hold",clamp(device.optInt("hold",50),10,90))
            .putInt("native_followup_limit",clamp(device.optInt("followup_limit",3),-1,100))
            .putInt("native_pause_ms",clamp(device.optInt("pause_ms",1700),900,3200))
            .putInt("mic_gain",clamp(device.optInt("mic_gain",100),50,200))
            .putInt("display_brightness",clamp(device.optInt("brightness",80),1,100))
            .putBoolean("screen_awake",device.optBoolean("screen_awake",true))
            .putBoolean("display_control_enabled",device.optBoolean("display_control_enabled",false))
            .apply();
        AudioOutputMode.applyRemote(ctx,device.optString(AudioOutputMode.KEY,""));
        applyExtraSettings(ctx,device);
        applyDisplay(ctx);
    }

    /** Apply HA-owned settings for both the live WebSocket and REST recovery.
     * Local camera capture remains explicitly started by the device owner.
     * Credentials, Android permissions and camera auto-start are never remote commands.
     */
    static void applyExtraSettings(Context ctx,JSONObject device){
        SharedPreferences prefs=ctx.getSharedPreferences(MainActivity.PREF,0);
        SharedPreferences.Editor edit=prefs.edit();
        if(device.has("followup_wait_ms"))edit.putInt(FollowupPolicy.LOCAL_TIMEOUT_MS,
            FollowupPolicy.timeoutMs(device.optInt("followup_wait_ms",FollowupPolicy.DEFAULT_TIMEOUT_MS)));
        if(device.has("keepalive_enabled"))edit.putBoolean("keepalive_enabled",device.optBoolean("keepalive_enabled",false));
        if(device.has("camera_refresh_seconds"))edit.putInt(CameraRefresh.KEY,
            CameraRefresh.normalize(device.optInt("camera_refresh_seconds",CameraRefresh.DEFAULT)));
        if(device.has("camera_motion"))edit.putBoolean("camera_motion",device.optBoolean("camera_motion",false));
        if(device.has("camera_approach"))edit.putBoolean(CameraApproach.ENABLED,device.optBoolean("camera_approach",false));
        if(device.has("approach_threshold"))edit.putInt(CameraApproach.THRESHOLD,
            clamp(device.optInt("approach_threshold",25),15,60));
        if(device.has("approach_hold"))edit.putInt(CameraApproach.HOLD,
            clamp(device.optInt("approach_hold",4),2,10));
        if(device.has("camera_lens")){
            String lens=device.optString("camera_lens","auto");
            if(lens.equals("auto")||lens.equals("front")||lens.equals("back"))edit.putString("camera_lens",lens);
        }
        if(device.has("ui_language")){
            String language=device.optString("ui_language","system");
            if(language.equals("de")||language.equals("en")||language.equals("system"))
                edit.putString("ui_language",language.equals("system")?"":language);
        }
        boolean diagnostics=device.optBoolean("voice_diagnostics_enabled",true);
        boolean changed=device.has("voice_diagnostics_enabled")&&
            diagnostics!=prefs.getBoolean(VoiceDiagnostics.ENABLED,true);
        edit.apply();
        if(changed)VoiceDiagnostics.enabled(ctx,diagnostics);
    }

    // WRITE_SETTINGS is explicitly opted into; brightness does not power down
    // or wake the physical screen, which remains under Android's control.
    static void applyDisplay(Context ctx){
        SharedPreferences prefs=ctx.getSharedPreferences(MainActivity.PREF,0);
        if(!prefs.getBoolean("display_control_enabled",false)||!Settings.System.canWrite(ctx))return;
        try{
            int brightness=clamp(prefs.getInt("display_brightness",80),1,100);
            int value=prefs.getBoolean("screen_awake",true)?Math.max(1,Math.round(brightness*255f/100f)):1;
            Settings.System.putInt(ctx.getContentResolver(),Settings.System.SCREEN_BRIGHTNESS,value);
        }catch(SecurityException ignored){}
    }

    static void report(Context ctx,String wakeStatus,String microphone) throws Exception{
        report(ctx,wakeStatus,microphone,"inactive");
    }
    static void report(Context ctx,String wakeStatus,String microphone,
                       String channel) throws Exception{
        JSONObject details=new JSONObject().put("wake_status",wakeStatus)
            .put("microphone",microphone).put("audio",AudioService.ui)
            .put("display",ctx.getSharedPreferences(MainActivity.PREF,0)
                .getBoolean("display_control_enabled",false)?"brightness_control":"android_managed");
        AudioManager am=(AudioManager)ctx.getSystemService(Context.AUDIO_SERVICE);
        boolean bluetooth=false;
        if(am!=null)for(AudioDeviceInfo device:am.getDevices(AudioManager.GET_DEVICES_OUTPUTS))
            if(device.getType()==AudioDeviceInfo.TYPE_BLUETOOTH_A2DP)bluetooth=true;
        details.put("bluetooth",bluetooth?"connected":"disconnected");
        details.put("control_channel",channel);
        int local=FollowupPolicy.localLimit(ctx.getSharedPreferences(MainActivity.PREF,0)
            .getInt(FollowupPolicy.LOCAL_LIMIT,FollowupPolicy.DEFAULT_LOCAL_LIMIT));
        details.put("local_followup_limit",local);
        BatteryManager battery=(BatteryManager)ctx.getSystemService(Context.BATTERY_SERVICE);
        if(battery!=null){
            int percent=battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
            if(percent>=0&&percent<=100)details.put("battery",percent);
        }
        try{details.put("app_version",ctx.getPackageManager()
            .getPackageInfo(ctx.getPackageName(),0).versionName);}catch(Exception ignored){}
        request(ctx,body(ctx,"report").put("telemetry",details));
    }

    static final class MicState {
        final boolean muted;
        final String voiceMode;
        final int revision,followupLimit;
        MicState(boolean muted,String voiceMode,int revision,int followupLimit){
            this.muted=muted;this.voiceMode=voiceMode;
            this.revision=revision;this.followupLimit=followupLimit;
        }
    }
    static MicState readMic(Context ctx) throws Exception {
        JSONObject dev=request(ctx,body(ctx,"get")).getJSONObject("device");
        AudioOutputMode.applyRemote(ctx,dev.optString(AudioOutputMode.KEY,""));
        MicState state=new MicState(dev.getBoolean("muted"),
            modeFor(dev.optString("voice_mode","wake")),
            dev.optInt("revision",0),clamp(dev.optInt("followup_limit",-1),-1,100));
        SharedPreferences prefs=ctx.getSharedPreferences(MainActivity.PREF,0);
        if(prefs.getBoolean("wake_muted",true)!=state.muted ||
           !state.voiceMode.equals(prefs.getString("native_voice_mode","wake")))
            prefs.edit().putBoolean("wake_muted",state.muted)
                .putString("native_voice_mode",state.voiceMode).apply();
        if(prefs.getInt("native_followup_limit",-1)!=state.followupLimit)
            prefs.edit().putInt("native_followup_limit",state.followupLimit).apply();
        return state;
    }
    /** Reports an applied, revisioned remote command; HA measures round-trip latency. */
    static boolean acknowledge(Context ctx,int revision,String channel) throws Exception{
        JSONObject result=request(ctx,body(ctx,"ack")
            .put("revision",revision).put("channel",channel));
        return result.optBoolean("accepted",false);
    }

    /** The three choices are committed atomically on the authenticated HA API. */
    static void writeMode(Context ctx,String selection) throws Exception {
        if(!selection.equals("mute")&&!selection.equals("wake")&&!selection.equals("continuous"))
            throw new IllegalArgumentException("Unknown microphone mode");
        register(ctx);
        JSONObject settings=new JSONObject().put("muted",selection.equals("mute"));
        if(!selection.equals("mute"))settings.put("voice_mode",selection);
        request(ctx,body(ctx,"configure").put("settings",settings));
    }

    /** User edits apply only to this installation. */
    static void write(Context ctx,String key,Object value) throws Exception {
        register(ctx);
        JSONObject setting=new JSONObject();
        if("muted".equals(key)&&value instanceof Boolean){
            setting.put("muted",value);
        }else if("voice_mode".equals(key)&&value instanceof String &&
                ("wake".equals(value)||"continuous".equals(value))){
            setting.put("voice_mode",value);
        }else if("word".equals(key)&&value instanceof String){
            setting.put("word",displayFor((String)value));
        }else if(("keepalive_enabled".equals(key)||"camera_motion".equals(key)||
                   "camera_approach".equals(key)||"voice_diagnostics_enabled".equals(key))&&value instanceof Boolean){
            setting.put(key,value);
        }else if(("camera_lens".equals(key)||"ui_language".equals(key))&&value instanceof String){
            setting.put(key,value);
        }else if(("strict".equals(key)||"cooldown".equals(key)||"hold".equals(key)||
                  "pause_ms".equals(key)||"mic_gain".equals(key)||"brightness".equals(key)||
                  "followup_limit".equals(key)||"followup_wait_ms".equals(key)||
                  "camera_refresh_seconds".equals(key)||"approach_threshold".equals(key)||
                  "approach_hold".equals(key))&&value instanceof Number){
            setting.put(key,((Number)value).intValue());
        }else if("room".equals(key)&&value instanceof String){
            setting.put("room",value);
        }else throw new IllegalArgumentException("Unknown Wake Pilot setting");
        request(ctx,body(ctx,"configure").put("settings",setting));
    }

    static boolean sendWake(Context ctx,String word) throws Exception {
        JSONObject response=request(ctx,body(ctx,"wake")
            .put("wakeword",word).put("timestamp_ms",System.currentTimeMillis()));
        return response.optBoolean("accepted",false);
    }
}
