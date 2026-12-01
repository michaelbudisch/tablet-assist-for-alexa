package de.tafa.devicebridge;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.os.BatteryManager;
import android.hardware.camera2.CameraCharacteristics;
import android.provider.Settings;
import java.util.ArrayList;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import com.google.zxing.client.android.Intents;
import com.journeyapps.barcodescanner.ScanOptions;

public class MainActivity extends Activity {
    private VoiceDiagnosticsPanel flowDiagnostics;
    static final String PREF = "tafa_device_bridge", KEY = "tafa_device_bridge_credentials", HTTP_CONSENT = "http_consent_base";
    private static final int SCAN_TOKEN = 100;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable refresh = new Runnable() {
        public void run() { advanceBridgeStart(); refreshStatus(); handler.postDelayed(this, 1000); }
    };
    private EditText urlInput, tokenInput;
    private CheckBox allowHttp;
    private Spinner cameraLens, cameraRefresh;
    private ArrayList<CameraPreviewController.Lens> availableCameras=new ArrayList<>();
    private static final int CAMERA_PERMISSION=220, BRIDGE_PERMISSIONS=221;
    private static final String CAMERA_ON_CONNECT="camera_on_connect";
    private boolean pendingCameraStart, pendingNativeQuestion, pendingWakePermission;
    private boolean bridgeStartPending, bridgePermissionRequested, bridgePermissionInProgress;
    private boolean wakeAfterDownload, resumed;
    private String consentForAddress = "";
    private TextView setupMessage, searchMessage;
    private Button searchButton;
    private LinearLayout searchResults;
    private HaDiscovery discovery;
    private boolean didAutoSearch;
    private int resultCount;
    private String selectedSection = "connection";
    private Spinner audioOutputChoice;
    private boolean updatingOutputChoice;

    @Override protected void attachBaseContext(Context base) { super.attachBaseContext(AppLanguage.wrap(base)); }

    private static SecretKey key() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (!store.containsAlias(KEY)) {
            KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
            generator.init(new KeyGenParameterSpec.Builder(KEY, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
            generator.generateKey();
        }
        return (SecretKey) store.getKey(KEY, null);
    }

    static String encrypt(String value) throws Exception {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, key());
        return Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP) + ":"
                + Base64.encodeToString(cipher.doFinal(value.getBytes(java.nio.charset.StandardCharsets.UTF_8)), Base64.NO_WRAP);
    }

    static String decrypt(String value) throws Exception {
        String[] parts = value.split(":", 2);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, key(), new GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)));
        return new String(cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)), java.nio.charset.StandardCharsets.UTF_8);
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(R.layout.activity_main);
        configureColumns();
        var prefs = getSharedPreferences(PREF, 0);
        if (state != null) {
            bridgeStartPending = state.getBoolean("bridge_start_pending");
            bridgePermissionRequested = state.getBoolean("bridge_permission_requested");
            bridgePermissionInProgress = state.getBoolean("bridge_permission_in_progress");
            wakeAfterDownload = state.getBoolean("wake_after_download");
            pendingCameraStart = state.getBoolean("pending_camera_start");
            pendingWakePermission = state.getBoolean("pending_wake_permission");
            pendingNativeQuestion = state.getBoolean("pending_native_question");
        }
        urlInput = findViewById(R.id.server_address);
        tokenInput = findViewById(R.id.token);
        allowHttp = findViewById(R.id.allow_http);
        setupMessage = findViewById(R.id.setup_message);
        searchButton = findViewById(R.id.search);
        searchMessage = findViewById(R.id.search_message);
        searchResults = findViewById(R.id.search_results);
        urlInput.setText(state == null ? prefs.getString("base", "") : state.getString("setup_base", ""));
        Object pendingToken = getLastNonConfigurationInstance();
        if (pendingToken instanceof String) tokenInput.setText((String) pendingToken);
        ((TextView) findViewById(R.id.token_note)).setText(prefs.contains("secret") ? R.string.token_saved : R.string.token_storage);
        ((TextView) findViewById(R.id.footer)).setText(getString(R.string.footer, BuildConfig.VERSION_NAME));
        ((TextView) findViewById(R.id.app_version)).setText(getString(R.string.app_version,BuildConfig.VERSION_NAME,BuildConfig.VERSION_CODE));

        allowHttp.setOnCheckedChangeListener((button, checked) -> consentForAddress = checked ? normalizedInput() : "");
        urlInput.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) { updateHttpConsent(); }
            public void afterTextChanged(Editable s) {}
        });
        updateHttpConsent();
        String savedConsent = state == null ? prefs.getString(HTTP_CONSENT, "") : state.getString(HTTP_CONSENT, "");
        if (HaAddress.isHttp(urlInput.getText().toString()) && !savedConsent.isEmpty()
                && savedConsent.equals(normalizedInput())) allowHttp.setChecked(true);

        findViewById(R.id.bluetooth_settings).setOnClickListener(v -> startActivity(new Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS)));
        findViewById(R.id.scan_token).setOnClickListener(v -> scanToken());
        findViewById(R.id.player_start).setOnClickListener(v -> startPlayer());
        findViewById(R.id.player_stop).setOnClickListener(v -> {
            stopService(new Intent(this, AudioService.class));
            setupMessage.setText("");
        });
        searchButton.setOnClickListener(v -> {
            if (discovery == null) searchHomeAssistant();
            else { stopDiscovery(); searchMessage.setText(R.string.search_finished); }
        });
        findViewById(R.id.diagnostics_toggle).setOnClickListener(v -> toggle(R.id.diagnostics_text));
        findViewById(R.id.help_toggle).setOnClickListener(v -> {
            boolean visible = toggle(R.id.help_details);
            ((Button) v).setText(visible ? R.string.help_collapse : R.string.help_expand);
        });
        findViewById(R.id.forget).setOnClickListener(v -> new AlertDialog.Builder(this)
                .setTitle(R.string.forget_title).setMessage(R.string.forget_help)
                .setNegativeButton(R.string.cancel, null).setPositiveButton(R.string.forget, (dialog, which) -> {
                    disconnectBridge();
                    stopDiscovery();
                    prefs.edit().remove("base").remove("secret").remove(HTTP_CONSENT).remove("room_audio_enabled").remove("wake_choice").apply();
                    tokenInput.setText(""); urlInput.setText("");
                    searchResults.removeAllViews(); searchMessage.setText("");
                    setupMessage.setText(R.string.credentials_removed);
                    ((TextView) findViewById(R.id.token_note)).setText(R.string.token_storage);
                }).show());
        CheckBox keepalive = findViewById(R.id.keepalive);
        keepalive.setChecked(prefs.getBoolean("keepalive_enabled", false));
        keepalive.setOnCheckedChangeListener((button, enabled) -> {
            if(prefs.getBoolean("keepalive_enabled",false)==enabled)return;
            prefs.edit().putBoolean("keepalive_enabled", enabled).apply();
            remoteWakeSetting("keepalive_enabled",enabled);
            if (AudioService.running) startService(new Intent(this, AudioService.class).setAction("update_keepalive"));
        });
        initializeAudioOutput();
        compactSettings();
        initializeNativeWake();
        initializeNativeAssistControls();
        findViewById(R.id.status_connect).setOnClickListener(v->{
            if(bridgeStartPending||AudioService.running||WakeWordService.running||CameraRelayService.running)disconnectBridge();
            else if(!getSharedPreferences(PREF,0).contains("secret"))showSection("connection",true);
            else connectBridge();
        });
        findViewById(R.id.status_speak).setOnClickListener(v->startNativeWake(true));
        findViewById(R.id.status_wake).setOnClickListener(v->{if(WakeWordService.running)stopService(new Intent(this,WakeWordService.class));else startNativeWake();});
        findViewById(R.id.status_camera).setOnClickListener(v->{if(CameraRelayService.running)stopService(new Intent(this,CameraRelayService.class));else requestCameraRelay();});
        findViewById(R.id.status_end_conversation).setOnClickListener(v->{
            if(WakeWordService.running)
                startService(new Intent(this,WakeWordService.class).setAction(WakeWordService.NATIVE_SETTINGS));
        });
        initializeCameraSettings();
        languageButton(R.id.language_de, "de");
        languageButton(R.id.language_en, "en");
        didAutoSearch = state != null && state.getBoolean("did_auto_search", false);
        initializeNavigation(state);
        flowDiagnostics=new VoiceDiagnosticsPanel(this);
    }


    private boolean connectBridge() {
        if (bridgePermissionInProgress) return true;
        if (!startPlayer(false)) return false;
        wakeAfterDownload = false;
        bridgeStartPending = true;
        bridgePermissionRequested = false;
        bridgePermissionInProgress = false;
        refreshStatus();
        return true;
    }

    private boolean hasPermission(String permission) {
        return checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
    }

    private void advanceBridgeStart() {
        if (!resumed || !AudioService.haConnected || bridgePermissionInProgress) return;
        var prefs = getSharedPreferences(PREF, 0);
        boolean launchVoice = !prefs.getBoolean("wake_muted", true) && !WakeWordService.running;
        if (bridgeStartPending) {
            boolean launchCamera = prefs.getBoolean(CAMERA_ON_CONNECT, false)
                    && !availableCameras.isEmpty() && !CameraRelayService.running;
            if (!bridgePermissionRequested) {
                ArrayList<String> permissions = new ArrayList<>();
                if (Build.VERSION.SDK_INT >= 33 && !hasPermission(Manifest.permission.POST_NOTIFICATIONS))
                    permissions.add(Manifest.permission.POST_NOTIFICATIONS);
                if (launchVoice && !hasPermission(Manifest.permission.RECORD_AUDIO))
                    permissions.add(Manifest.permission.RECORD_AUDIO);
                if (launchCamera && !hasPermission(Manifest.permission.CAMERA))
                    permissions.add(Manifest.permission.CAMERA);
                bridgePermissionRequested = true;
                if (!permissions.isEmpty()) {
                    bridgePermissionInProgress = true;
                    requestPermissions(permissions.toArray(new String[0]), BRIDGE_PERMISSIONS);
                    return;
                }
            }
            bridgeStartPending = false;
            if (launchCamera && hasPermission(Manifest.permission.CAMERA)) requestCameraRelay();
            wakeAfterDownload = launchVoice && hasPermission(Manifest.permission.RECORD_AUDIO);
        }
        if (!wakeAfterDownload) return;
        if (!launchVoice || !hasPermission(Manifest.permission.RECORD_AUDIO)) {
            wakeAfterDownload = false;
            return;
        }
        boolean needsModel = !"continuous".equals(prefs.getString("native_voice_mode", "wake"))
                && !WakeModelInstaller.installed(this);
        if (needsModel) {
            installWakeModel();
            return;
        }
        wakeAfterDownload = false;
        startWakeService(false);
    }

    private void disconnectBridge(){
        bridgeStartPending = false;
        wakeAfterDownload = false;
        pendingCameraStart = false;
        pendingWakePermission = false;
        pendingNativeQuestion = false;
        getSharedPreferences(PREF,0).edit().putBoolean("room_audio_enabled",false).apply();
        stopService(new Intent(this,WakeWordService.class));
        stopService(new Intent(this,CameraRelayService.class));
        stopService(new Intent(this,AudioService.class));
    }
    private void initializeAudioOutput(){
        audioOutputChoice=findViewById(R.id.audio_output_mode);
        audioOutputChoice.setAdapter(BridgeChoices.create(this,java.util.Arrays.asList(
            getString(R.string.output_auto),getString(R.string.output_bluetooth),getString(R.string.output_tablet))));
        refreshAudioOutputChoice();
        audioOutputChoice.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int position,long id){
                String mode=AudioOutputMode.MODES[position];
                if(updatingOutputChoice||mode.equals(AudioOutputMode.get(MainActivity.this)))return;
                AudioOutputMode.choose(MainActivity.this,mode);
                if(getSharedPreferences(PREF,0).contains("secret"))new Thread(()->{
                    try{WakePilotSettings.register(MainActivity.this);WakePilotSettings.syncAudioOutput(MainActivity.this);}
                    catch(Exception ignored){/* Audio service retries the locally saved selection. */}
                },"TAFA-Audio-Settings").start();
            }
        });
    }
    private void refreshAudioOutputChoice(){
        if(audioOutputChoice==null)return;
        int index=java.util.Arrays.asList(AudioOutputMode.MODES).indexOf(AudioOutputMode.get(this));
        if(audioOutputChoice.getSelectedItemPosition()!=index){
            updatingOutputChoice=true;audioOutputChoice.setSelection(index);updatingOutputChoice=false;
        }
    }
    /** Compact settings index: only the selected group expands; preserve all existing controls. */
    private void compactSettings(){
        LinearLayout settings=findViewById(R.id.section_settings);
        if(settings.getChildCount()!=10)return;
        View[] cards=new View[10];
        for(int i=0;i<cards.length;i++)cards[i]=settings.getChildAt(i);
        settings.removeAllViews();
        int[][] groups={{0},{2,5,1},{3},{4},{6,7},{8,9}};
        int[] titles={R.string.group_audio,R.string.group_voice,R.string.group_room,
            R.string.group_advanced,R.string.group_device,R.string.group_support};
        LinearLayout[] panels=new LinearLayout[groups.length];
        Button[] headers=new Button[groups.length];
        for(int i=0;i<groups.length;i++){
            final int selected=i;
            Button header=new Button(this,null,0,R.style.Action);
            header.setTag("settings_group_"+i);
            header.setText(getString(titles[i])+"  ▾");
            header.setAllCaps(false);header.setGravity(Gravity.CENTER_VERTICAL|Gravity.START);
            settings.addView(header,new LinearLayout.LayoutParams(-1,dp(52)));
            headers[i]=header;
            LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);
            settings.addView(panel,new LinearLayout.LayoutParams(-1,-2));
            panels[i]=panel;panel.setVisibility(View.GONE);
            for(int card:groups[i])panel.addView(cards[card]);
            header.setOnClickListener(v->{
                boolean expand=panel.getVisibility()!=View.VISIBLE;
                for(int k=0;k<panels.length;k++){
                    boolean open=k==selected&&expand;
                    panels[k].setVisibility(open?View.VISIBLE:View.GONE);
                    headers[k].setText(getString(titles[k])+(open?"  ▴":"  ▾"));
                    headers[k].setSelected(open);
                }
                if(expand)header.post(()->header.requestRectangleOnScreen(new android.graphics.Rect(0,0,header.getWidth(),header.getHeight()),true));
            });
        }
    }
    private void initializeNavigation(Bundle state) {
        String initial = getSharedPreferences(PREF, 0).contains("secret") ? "status" : "connection";
        for (String section : new String[]{"status", "connection", "settings"}) {
            int id = section.equals("status") ? R.id.nav_status
                    : section.equals("connection") ? R.id.nav_connection : R.id.nav_settings;
            findViewById(id).setOnClickListener(v -> showSection(section, true));
        }
        findViewById(R.id.connection_start).setOnClickListener(v -> {
            if (connectBridge()) showSection("status", true);
        });
        findViewById(R.id.diagnostics_toggle).setOnClickListener(v -> toggle(R.id.diagnostics_text));
        if (state != null) {
            findViewById(R.id.diagnostics_text).setVisibility(
                    state.getBoolean("diagnostics_open", false) ? View.VISIBLE : View.GONE);
            boolean helpOpen=state.getBoolean("help_open",false);
            findViewById(R.id.help_details).setVisibility(helpOpen?View.VISIBLE:View.GONE);
            ((Button)findViewById(R.id.help_toggle)).setText(helpOpen?
                    R.string.help_collapse:R.string.help_expand);
        }
        String restored = state == null ? getIntent().getStringExtra("open_section") :
                state.getString("visible_section", initial);
        showSection(restored == null ? initial : restored, false);
    }

    private void showSection(String section, boolean scrollToTop) {
        // Keep old saved tabs from releases <=1.0.6 compatible.
        if ("voice".equals(section) || "help".equals(section)) section = "settings";
        if (!section.equals("status") && !section.equals("connection")
                && !section.equals("settings")) section = "status";
        selectedSection=section;
        int[] panels={R.id.section_status,R.id.section_connection,R.id.section_settings};
        int[] tabs={R.id.nav_status,R.id.nav_connection,R.id.nav_settings};
        int[] titles={R.string.section_status_title,R.string.section_connection_title,
                      R.string.section_settings_title};
        int[] descriptions={R.string.section_status_description,R.string.section_connection_description,
                             R.string.section_settings_description};
        String[] keys={"status","connection","settings"};
        for (int i=0;i<keys.length;i++) {
            boolean active=keys[i].equals(section);
            findViewById(panels[i]).setVisibility(active?View.VISIBLE:View.GONE);
            findViewById(tabs[i]).setSelected(active);
            if (active) {
                ((TextView)findViewById(R.id.section_heading)).setText(titles[i]);
                ((TextView)findViewById(R.id.section_description)).setText(descriptions[i]);
            }
        }
        if (scrollToTop) {
            View focused=getCurrentFocus();
            if (focused!=null) {
                android.view.inputmethod.InputMethodManager keyboard=
                    getSystemService(android.view.inputmethod.InputMethodManager.class);
                if (keyboard!=null)keyboard.hideSoftInputFromWindow(focused.getWindowToken(),0);
                focused.clearFocus();
            }
            findViewById(R.id.page_content).requestFocus();
            findViewById(R.id.main_scroll).post(()->
                    ((ScrollView)findViewById(R.id.main_scroll)).scrollTo(0,0));
        }
    }

    private void refreshBridgeOverview() {
        String state = WakeWordService.status;
        int label = R.string.wake_stopped;
        int color = R.color.muted;
        if (state.contains("error")) { label = R.string.wake_error_state; color = R.color.warn; }
        else if (WakeWordService.running) {
            color = R.color.secondary;
            if (state.equals("loading")) label = R.string.wake_loading_state;
            else if (state.equals("muted")) label = R.string.wake_muted_state;
            else if (state.startsWith("listening:")) label = R.string.wake_listening;
            else label = R.string.wake_handoff_state;
        }
        for (int id : new int[]{R.id.overview_wake_status, R.id.wake_runtime_status}) {
            TextView view = findViewById(id);
            view.setText(label);
            view.setTextColor(getColor(color));
        }
        if (!wakeDownloading) {
            ((TextView)findViewById(R.id.wake_model_status)).setText(
                    WakeModelInstaller.installed(this) ? R.string.wake_ready : R.string.wake_model_missing);
        }
        wakeInstall.setEnabled(!wakeDownloading && !WakeWordService.running);
        findViewById(R.id.wake_start).setEnabled(!WakeWordService.running && !wakeDownloading);
        findViewById(R.id.wake_stop).setEnabled(WakeWordService.running);
        findViewById(R.id.wake_mute_toggle).setEnabled(WakeWordService.running);
        refreshNativeAssistStatus();
    }

    private static final int WAKE_MICROPHONE_PERMISSION = 120;
    private static final String[] WAKE_KEYS={"hey_jarvis","jarvis","alexa","all"};
    private Spinner wakeChoice;
    private Spinner nativeModeSelect;
    private EditText wakeRoomName;
    private Button wakeInstall;
    private TextView wakeStatus;
    private boolean wakeDownloading=false;
    private SeekBar wakeStrictSlider,wakeCooldownSlider,wakeHoldSlider;
    private Button wakeMuteButton;
    private boolean wakeSliderBeingDragged=false;

    private void configureWakeSlider(SeekBar slider,String pref,int min,int step,int label){
        final android.content.SharedPreferences prefs=getSharedPreferences(PREF,0);
        int def=pref.equals("wake_strict")?1:pref.equals("wake_cooldown")?12:50;
        slider.setProgress((prefs.getInt(pref,def)-min)/step);
        slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar bar,int progress,boolean fromUser){
                updateWakeSliderLabel(label,min+progress*step);
            }
            public void onStartTrackingTouch(SeekBar bar){wakeSliderBeingDragged=true;}
            public void onStopTrackingTouch(SeekBar bar){
                wakeSliderBeingDragged=false;
                int value=min+bar.getProgress()*step;
                prefs.edit().putInt(pref,value).apply();
                remoteWakeSetting(pref.equals("wake_strict")?"strict":
                    pref.equals("wake_cooldown")?"cooldown":"hold",value);
            }
        });
        updateWakeSliderLabel(label,min+slider.getProgress()*step);
    }

    private void updateWakeSliderLabel(int label,int value){
        TextView target=findViewById(label);
        if(label==R.id.wake_strict_label)
            target.setText(getString(R.string.wake_strict_label).replace("1 of 3",value+" of 3").replace("1 von 3",value+" von 3"));
        else if(label==R.id.wake_cooldown_label)
            target.setText(getString(R.string.wake_cooldown_label).replace("12",Integer.toString(value)));
        else target.setText(getString(R.string.wake_hold_label).replace("50",Integer.toString(value)));
    }

    private void remoteWakeSetting(String setting,Object value){
        new Thread(()->{
            try{
                WakePilotSettings.write(this,setting,value);
                if("room".equals(setting)){
                    var prefs=getSharedPreferences(PREF,0);
                    if(String.valueOf(value).equals(prefs.getString("wake_room_name","")))
                        prefs.edit().putBoolean("wake_room_name_pending",false).apply();
                }
            }catch(Exception e){
                android.util.Log.w("TAFAWake","Unable to save HA wakeword setting",e);
                runOnUiThread(()->wakeStatus.setText(getString(R.string.wake_save_error,
                    e.getClass().getSimpleName())));
            }
        },"TAFAWakeSettingsUpdate").start();
    }

    private void remoteMicMode(String mode){
        new Thread(()->{
            try{WakePilotSettings.writeMode(this,mode);}
            catch(Exception failure){
                android.util.Log.w("TAFAWake","Unable to save native microphone mode",failure);
                runOnUiThread(()->wakeStatus.setText(getString(R.string.wake_save_error,
                    failure.getClass().getSimpleName())));
            }
        },"TAFA-NativeMicMode").start();
    }

    private void refreshWakeConfigUi(){
        if(wakeChoice==null||wakeSliderBeingDragged)return;
        var prefs=getSharedPreferences(PREF,0);
        String choice=prefs.getString("wake_choice","hey_jarvis");
        for(int i=0;i<WAKE_KEYS.length;i++){
            if(WAKE_KEYS[i].equals(choice)&&wakeChoice.getSelectedItemPosition()!=i){
                wakeChoice.setSelection(i);
                break;
            }
        }
        int strict=prefs.getInt("wake_strict",1),cooldown=prefs.getInt("wake_cooldown",12),hold=prefs.getInt("wake_hold",50);
        if(wakeStrictSlider.getProgress()!=strict-1)wakeStrictSlider.setProgress(strict-1);
        if(wakeCooldownSlider.getProgress()!=cooldown-3)wakeCooldownSlider.setProgress(cooldown-3);
        if(wakeHoldSlider.getProgress()!=(hold-10)/5)wakeHoldSlider.setProgress((hold-10)/5);
        wakeMuteButton.setText(prefs.getBoolean("wake_muted",true)?
            R.string.wake_unmute_button:R.string.wake_mute_button);
        if(nativeModeSelect!=null){
            int desired=prefs.getBoolean("wake_muted",true)?0:
                "continuous".equals(prefs.getString("native_voice_mode","wake"))?2:1;
            if(nativeModeSelect.getSelectedItemPosition()!=desired)
                nativeModeSelect.setSelection(desired);
        }
    }



    private void initializeNativeWake(){
        var preferences=getSharedPreferences(PREF,0);
        wakeRoomName=findViewById(R.id.wake_room_name);
        wakeRoomName.setText(preferences.getString("wake_room_name",""));
        wakeRoomName.setOnEditorActionListener((v,actionId,event)->{
            wakeRoomName.clearFocus();return false;
        });
        wakeRoomName.setOnFocusChangeListener((v,focus)->{
            if(!focus&&WakeWordService.running){
                remoteWakeSetting("room",wakeRoomName.getText().toString().trim());
            }
        });
        wakeRoomName.addTextChangedListener(new TextWatcher(){
            @Override public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            @Override public void onTextChanged(CharSequence s,int start,int before,int count){}
            @Override public void afterTextChanged(Editable e){
                preferences.edit().putString("wake_room_name",e.toString().trim())
                    .putBoolean("wake_room_name_pending",true).apply();
            }
        });
        if (WakeModelInstaller.installed(this))
            ((TextView)findViewById(R.id.wake_model_status)).setText(R.string.wake_ready);
        ((TextView)findViewById(R.id.wake_device_id)).setText(
            getString(R.string.wake_device_id,WakeDeviceIdentity.get(this)));
        wakeChoice=findViewById(R.id.wake_choice);
        wakeInstall=findViewById(R.id.wake_model_install);
        wakeStatus=findViewById(R.id.wake_status);
        ArrayAdapter<CharSequence> adapter=ArrayAdapter.createFromResource(this,R.array.wake_choices,
                R.layout.spinner_selected);
        adapter.setDropDownViewResource(R.layout.spinner_dropdown);
        wakeChoice.setAdapter(adapter);
        String saved=preferences.getString("wake_choice","hey_jarvis");
        for(int i=0;i<WAKE_KEYS.length;i++)if(WAKE_KEYS[i].equals(saved))wakeChoice.setSelection(i);
        wakeChoice.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int index,long id){
                if(index>=0&&index<WAKE_KEYS.length){
                    String newChoice=WAKE_KEYS[index];
                    if(!newChoice.equals(preferences.getString("wake_choice","hey_jarvis"))){
                        preferences.edit().putString("wake_choice",newChoice).apply();
                        remoteWakeSetting("word",newChoice);
                    }
                }
            }
        });
        wakeInstall.setOnClickListener(v -> installWakeModel());
        wakeStrictSlider=findViewById(R.id.wake_strict_slider);
        wakeCooldownSlider=findViewById(R.id.wake_cooldown_slider);
        wakeHoldSlider=findViewById(R.id.wake_hold_slider);
        configureWakeSlider(wakeStrictSlider,"wake_strict",1,1,R.id.wake_strict_label);
        configureWakeSlider(wakeCooldownSlider,"wake_cooldown",3,1,R.id.wake_cooldown_label);
        configureWakeSlider(wakeHoldSlider,"wake_hold",10,5,R.id.wake_hold_label);
        wakeMuteButton=findViewById(R.id.wake_mute_toggle);
        wakeMuteButton.setOnClickListener(v->{
            boolean newMuted=!preferences.getBoolean("wake_muted",true);
            preferences.edit().putBoolean("wake_muted",newMuted).apply();
            remoteWakeSetting("muted",newMuted);
            refreshWakeConfigUi();
        });
        refreshWakeConfigUi();
        findViewById(R.id.wake_start).setOnClickListener(v->startNativeWake());
        findViewById(R.id.wake_stop).setOnClickListener(v->{
            stopService(new Intent(this,WakeWordService.class));
            wakeStatus.setText("");
        });
    }

    private void installWakeModel() {
        if (wakeDownloading || WakeWordService.running) return;
        TextView modelStatus = findViewById(R.id.wake_model_status);
        wakeDownloading = true;
        wakeInstall.setEnabled(false);
        modelStatus.setText(R.string.wake_model_downloading);
        wakeStatus.setText(R.string.wake_model_downloading);
        new Thread(() -> {
            String failure = null;
            try {
                WakeModelInstaller.install(getApplicationContext(), progress -> runOnUiThread(() -> {
                    if (isDestroyed()) return;
                    modelStatus.setText(progress);
                    wakeStatus.setText(progress);
                }));
            } catch (Exception error) {
                failure = getString(R.string.wake_download_failed, error.getMessage() == null
                        ? error.getClass().getSimpleName() : error.getMessage());
            }
            String errorMessage = failure;
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                wakeDownloading = false;
                wakeInstall.setEnabled(true);
                if (errorMessage == null) {
                    modelStatus.setText(R.string.wake_ready);
                    advanceBridgeStart();
                } else {
                    if (wakeAfterDownload) Toast.makeText(this, errorMessage, Toast.LENGTH_LONG).show();
                    wakeAfterDownload = false;
                    modelStatus.setText(errorMessage);
                    wakeStatus.setText(errorMessage);
                }
            });
        }, "TAFAWakeModelDownload").start();
    }

    private void initializeNativeAssistControls(){
        var preferences=getSharedPreferences(PREF,0);
        nativeModeSelect=findViewById(R.id.native_voice_mode);
        nativeModeSelect.setAdapter(ArrayAdapter.createFromResource(this,
            R.array.native_mic_modes,android.R.layout.simple_spinner_dropdown_item));
        int initial=preferences.getBoolean("wake_muted",true)?0:
            "continuous".equals(preferences.getString("native_voice_mode","wake"))?2:1;
        nativeModeSelect.setSelection(initial);
        nativeModeSelect.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int index,long id){
                String mode=index==0?"mute":index==2?"continuous":"wake";
                boolean nextMuted="mute".equals(mode);
                boolean previousMuted=preferences.getBoolean("wake_muted",true);
                String previousMode=preferences.getString("native_voice_mode","wake");
                String nextVoice=nextMuted?previousMode:mode;
                if(nextMuted==previousMuted&&nextVoice.equals(previousMode))return;
                preferences.edit().putBoolean("wake_muted",nextMuted)
                    .putString("native_voice_mode",nextVoice).apply();
                remoteMicMode(mode);
            }
        });
        CheckBox enabled=findViewById(R.id.native_assist_enabled);
        CheckBox followups=findViewById(R.id.native_followup_enabled);
        SeekBar pause=findViewById(R.id.native_pause_slider);
        TextView pauseLabel=findViewById(R.id.native_pause_label);
        SeekBar followupWindow=findViewById(R.id.native_followup_timeout_slider);
        TextView followupWindowLabel=findViewById(R.id.native_followup_timeout_label);
        Button test=findViewById(R.id.native_assist_test);
        // Native HA Assist + tablet Bluetooth is the only audio route.
        // Opt-in follow-up ceiling; HA may reduce it without opening the Android UI.
        enabled.setChecked(true);
        enabled.setVisibility(View.GONE);
        followups.setVisibility(View.GONE);
        CheckBox questions=findViewById(R.id.automation_question_opt_in);
        questions.setChecked(preferences.getBoolean(WakeWordService.QUESTION_OPT_IN,false));
        questions.setOnCheckedChangeListener((button,checked)->{
            preferences.edit().putBoolean(WakeWordService.QUESTION_OPT_IN,checked).apply();
            if(!checked)WakeWordService.cancelLocalQuestion();
        });
        preferences.edit().putBoolean("native_assist_enabled",true).apply();
        Spinner limit=findViewById(R.id.native_followup_limit);
        ArrayList<String> choices=new ArrayList<>();
        final int[] followupValues={0,1,2,3,4,5,6,7,8,9,10,20,50,100,-1};
        choices.add(getString(R.string.followup_wakeword_only));
        for(int i=1;i<followupValues.length;i++){
            int count=followupValues[i];
            choices.add(count==-1?getString(R.string.followup_unlimited):
                getResources().getQuantityString(R.plurals.followup_count,count,count));
        }
        limit.setAdapter(BridgeChoices.create(this,choices));
        int current=FollowupPolicy.localLimit(preferences.getInt(FollowupPolicy.LOCAL_LIMIT,FollowupPolicy.DEFAULT_LOCAL_LIMIT));
        int initialFollowup=0;
        for(int i=0;i<followupValues.length;i++)if(followupValues[i]==current)initialFollowup=i;
        limit.setSelection(initialFollowup);
        limit.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int index,long id){
                int value=followupValues[index];
                if(value==preferences.getInt(FollowupPolicy.LOCAL_LIMIT,FollowupPolicy.DEFAULT_LOCAL_LIMIT))return;
                preferences.edit().putInt(FollowupPolicy.LOCAL_LIMIT,value).apply();
                remoteWakeSetting("followup_limit",value);
                if(WakeWordService.running)
                    startService(new Intent(MainActivity.this,WakeWordService.class)
                        .setAction(WakeWordService.NATIVE_SETTINGS));
            }
        });
        int waitMs=FollowupPolicy.timeoutMs(preferences.getInt(
            FollowupPolicy.LOCAL_TIMEOUT_MS,FollowupPolicy.DEFAULT_TIMEOUT_MS));
        followupWindow.setProgress((waitMs-2000)/1000);
        followupWindowLabel.setText(getString(R.string.followup_timeout_label,waitMs/1000));
        followupWindow.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            @Override public void onProgressChanged(SeekBar bar,int progress,boolean fromUser){
                followupWindowLabel.setText(getString(R.string.followup_timeout_label,2+progress));
            }
            @Override public void onStartTrackingTouch(SeekBar bar){}
            @Override public void onStopTrackingTouch(SeekBar bar){
                int ms=FollowupPolicy.timeoutMs(2000+1000*bar.getProgress());
                if(preferences.getInt(FollowupPolicy.LOCAL_TIMEOUT_MS,FollowupPolicy.DEFAULT_TIMEOUT_MS)==ms)return;
                preferences.edit().putInt(FollowupPolicy.LOCAL_TIMEOUT_MS,ms).apply();
                remoteWakeSetting("followup_wait_ms",ms);
            }
        });
        int value=Math.max(900,Math.min(3200,preferences.getInt("native_pause_ms",1700)));
        pause.setProgress((value-900)/100);
        pauseLabel.setText(getString(R.string.native_pause_label,value));
        pause.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            @Override public void onProgressChanged(SeekBar bar,int progress,boolean fromUser){
                int ms=900+100*progress;
                pauseLabel.setText(getString(R.string.native_pause_label,ms));
                // Slider changes are committed once on release below.
            }
            @Override public void onStartTrackingTouch(SeekBar bar){}
            @Override public void onStopTrackingTouch(SeekBar bar){
                int ms=900+100*bar.getProgress();
                preferences.edit().putInt("native_pause_ms",ms).apply();
                remoteWakeSetting("pause_ms",ms);
            }
        });
        findViewById(R.id.display_permission).setOnClickListener(v->{
            Intent settings=new Intent(android.provider.Settings.ACTION_MANAGE_WRITE_SETTINGS,
                android.net.Uri.parse("package:"+getPackageName()));
            startActivity(settings);
        });
        test.setOnClickListener(v->startNativeWake(true));
        refreshNativeAssistStatus();
    }

    private void refreshNativeAssistStatus(){
        TextView current=findViewById(R.id.native_assist_status);
        if(current==null)return;
        String stage=WakeWordService.status;
        if(!WakeWordService.running){
            current.setText(R.string.native_assist_inactive);
        }else if(stage.startsWith("native_error:")){
            current.setText(getString(R.string.native_state_error)+": "+stage.substring(13));
        }else if(stage.startsWith("native_")){
            int label;
            switch(stage){
                case "native_connecting": case "native_connected":
                    label=R.string.native_state_connecting;break;
                case "native_followup":label=R.string.native_state_followup;break;
                case "native_authenticating":label=R.string.native_state_authenticating;break;
                case "native_waiting_for_stt":case "native_starting_microphone":
                    label=R.string.native_state_waiting;break;
                case "native_listening":label=R.string.native_state_listening;break;
                case "native_transcribing":label=R.string.native_state_transcribing;break;
                case "native_thinking":case "native_processing":
                    label=R.string.native_state_thinking;break;
                case "native_generating_voice":label=R.string.native_state_voice;break;
                case "native_sending_audio":case "native_waiting_for_playback":
                    label=R.string.native_state_playback;break;
                case "native_buffering":label=R.string.native_state_buffering;break;
                case "native_playing":label=R.string.native_state_playing;break;
                case "native_answer_completed":label=R.string.native_state_done;break;
                case "native_no_speech":case "native_no_reply":
                    label=R.string.native_state_no_reply;break;
                default:label=R.string.native_state_waiting;break;
            }
            current.setText(label);
        }else current.setText(stage.startsWith("listening:")?
            getString(R.string.native_state_ready):stage);
        Button test=findViewById(R.id.native_assist_test);
        if(test!=null)test.setEnabled(WakeWordService.running&&AudioService.running);
    }

    private boolean saveConnectionForWake(){
        try{
            String base=HaAddress.validate(urlInput.getText().toString(),
                allowHttp.isChecked()&&normalizedInput().equals(consentForAddress));
            var prefs=getSharedPreferences(PREF,0);
            String token=tokenInput.getText().toString().trim();
            if(token.isEmpty()&&!prefs.contains("secret"))
                throw new IllegalArgumentException("token_required");
            if(token.isEmpty()&&!base.equals(HaAddress.normalize(prefs.getString("base",""))))
                throw new IllegalArgumentException("token_server_changed");
            var editor=prefs.edit().putString("base",base);
            if(HaAddress.isHttp(base))editor.putString(HTTP_CONSENT,base);
            else editor.remove(HTTP_CONSENT);
            if(!token.isEmpty())editor.putString("secret",encrypt(token));
            editor.apply();
            tokenInput.setText("");
            ((TextView)findViewById(R.id.token_note)).setText(R.string.token_saved);
            // Saving the wakeword connection does not opt into audio playback.
            return true;
        }catch(Exception error){
            wakeStatus.setText(AppLanguage.error(this,error));
            return false;
        }
    }

    private void startNativeWake(){startNativeWake(false);}

    private void startNativeWake(boolean manual){
        pendingNativeQuestion=manual;
        if(!WakeModelInstaller.installed(this)&&
                !"continuous".equals(getSharedPreferences(PREF,0).getString("native_voice_mode","wake"))){
            pendingNativeQuestion=false;
            showSection("settings",true);
            View voiceGroup=findViewById(R.id.section_settings).findViewWithTag("settings_group_1");
            if(voiceGroup!=null&&!wakeInstall.isShown())voiceGroup.performClick();
            wakeStatus.setText(R.string.wake_model_missing);
            Toast.makeText(this,R.string.wake_model_missing,Toast.LENGTH_LONG).show();
            return;
        }
        if(!saveConnectionForWake()){
            pendingNativeQuestion=false;
            setupMessage.setText(wakeStatus.getText());
            showSection("connection",true);return;
        }
        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){
            wakeStatus.setText(R.string.wake_permission);
            pendingWakePermission = true;
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},WAKE_MICROPHONE_PERMISSION);
            return;
        }
        pendingNativeQuestion=false;
        startWakeService(manual);
    }

    private void startWakeService(boolean manual) {
        if(manual&&WakeWordService.running&&WakeWordService.muted){
            Toast.makeText(this,R.string.quick_microphone_muted,Toast.LENGTH_LONG).show();
            return;
        }
        if(manual&&!AudioService.running&&!startPlayer())return;
        try{
            startForegroundService(new Intent(this,WakeWordService.class)
                .setAction(manual?WakeWordService.NATIVE_TEST:WakeWordService.START));
            wakeStatus.setText("");
        }catch(Exception error){
            wakeStatus.setText(getString(R.string.wake_download_failed,
                error.getMessage()==null?error.getClass().getSimpleName():error.getMessage()));
        }
    }

    @Override public void onRequestPermissionsResult(int requestCode,String[] permissions,int[] grants){
        super.onRequestPermissionsResult(requestCode,permissions,grants);
        if (requestCode == BRIDGE_PERMISSIONS) {
            bridgePermissionInProgress = false;
            advanceBridgeStart();
            return;
        }
        if(requestCode==CAMERA_PERMISSION){
            boolean pending=pendingCameraStart;
            pendingCameraStart=false;
            if(pending&&grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED)
                requestCameraRelay();
            else if(pending)((TextView)findViewById(R.id.camera_relay_status))
                    .setText(R.string.camera_denied);
            return;
        }
        if(requestCode!=WAKE_MICROPHONE_PERMISSION || !pendingWakePermission)return;
        pendingWakePermission = false;
        if(grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED)startNativeWake(pendingNativeQuestion);
        else {pendingNativeQuestion=false;wakeStatus.setText(R.string.wake_permission);
            Toast.makeText(this,R.string.wake_permission,Toast.LENGTH_LONG).show();}
    }

    private void configureColumns() {
        int width = getResources().getConfiguration().screenWidthDp;
        GridLayout quickActions=findViewById(R.id.status_quick_actions);
        int quickColumns=getResources().getConfiguration().fontScale>=1.3f?1:width>=600?3:2;
        quickActions.setColumnCount(quickColumns);
        int[] actions={R.id.status_connect,R.id.status_speak,R.id.status_wake,
                R.id.status_camera,R.id.status_end_conversation};
        for(int i=0;i<actions.length;i++){
            GridLayout.LayoutParams action=new GridLayout.LayoutParams(
                    GridLayout.spec(i/quickColumns),GridLayout.spec(i%quickColumns,1f));
            action.width=0;action.height=GridLayout.LayoutParams.WRAP_CONTENT;
            action.setMargins(dp(4),dp(4),dp(4),dp(4));
            findViewById(actions[i]).setLayoutParams(action);
        }
        int tabColumns = getResources().getConfiguration().fontScale >= 1.3f || width < 360 ? 1 : 3;
        GridLayout navigation = findViewById(R.id.section_tabs);
        navigation.setColumnCount(tabColumns);
        int[] tabIds = {R.id.nav_status, R.id.nav_connection, R.id.nav_settings};
        for (int i = 0; i < tabIds.length; i++) {
            GridLayout.LayoutParams tab = new GridLayout.LayoutParams(
                    GridLayout.spec(i / tabColumns), GridLayout.spec(i % tabColumns, 1f));
            tab.width = 0;
            tab.height = dp(tabColumns == 1 ? 52 : 48);
            tab.setMargins(dp(2), dp(2), dp(2), dp(2));
            findViewById(tabIds[i]).setLayoutParams(tab);
        }
        if (width < 380 || getResources().getConfiguration().fontScale >= 1.3f) {
            ((LinearLayout)findViewById(R.id.brand_header)).setOrientation(LinearLayout.VERTICAL);
            findViewById(R.id.brand_logo).setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, dp(80)));
            LinearLayout tools = findViewById(R.id.brand_tools);
            tools.setLayoutParams(new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
            tools.setOrientation(LinearLayout.HORIZONTAL);
            tools.setGravity(Gravity.CENTER_VERTICAL);
            findViewById(R.id.app_version).setLayoutParams(new LinearLayout.LayoutParams(
                    0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        }
        if (width >= 840 && getResources().getConfiguration().fontScale < 1.4f) {
            ((LinearLayout) findViewById(R.id.columns)).setOrientation(LinearLayout.HORIZONTAL);
            findViewById(R.id.setup_column).setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1.15f));
            LinearLayout.LayoutParams right = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
            right.setMarginStart(dp(20));
            findViewById(R.id.player_column).setLayoutParams(right);
        }
        if (width > 1180) findViewById(R.id.page_content).setLayoutParams(
                new FrameLayout.LayoutParams(dp(1180), FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.CENTER_HORIZONTAL));
    }

    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    private void languageButton(int id, String language) {
        Button button = findViewById(id);
        boolean selected = getResources().getConfiguration().getLocales().get(0).getLanguage().equals(language);
        button.setBackgroundResource(selected ? R.drawable.bg_primary : R.drawable.bg_button);
        button.setTextColor(getColor(selected ? R.color.accent_ink : R.color.ink));
        button.setSelected(selected);
        button.setOnClickListener(v -> {
            if (selected) return;
            getSharedPreferences(PREF, 0).edit().putString("ui_language", language).apply();
            remoteWakeSetting("ui_language",language);
            if (AudioService.running) startService(new Intent(this, AudioService.class).setAction("refresh_ui"));
            if (CameraRelayService.running) startService(new Intent(this, CameraRelayService.class).setAction("refresh_ui"));
            recreate();
        });
    }

    private boolean toggle(int id) {
        View view = findViewById(id);
        boolean visible = view.getVisibility() != View.VISIBLE;
        view.setVisibility(visible ? View.VISIBLE : View.GONE);
        return visible;
    }

    private String normalizedInput() {
        try { return HaAddress.normalize(urlInput.getText().toString()); }
        catch (IllegalArgumentException e) { return ""; }
    }

    private void updateHttpConsent() {
        boolean http = HaAddress.isHttp(urlInput.getText().toString());
        findViewById(R.id.http_panel).setVisibility(http ? View.VISIBLE : View.GONE);
        if (!http || !normalizedInput().equals(consentForAddress)) allowHttp.setChecked(false);
    }

    private boolean startPlayer() { return startPlayer(true); }

    private boolean startPlayer(boolean requestNotifications) {
        setupMessage.setText("");
        try {
            String base = HaAddress.validate(urlInput.getText().toString(), allowHttp.isChecked() && normalizedInput().equals(consentForAddress));
            String token = tokenInput.getText().toString().trim();
            var prefs = getSharedPreferences(PREF, 0);
            if (token.isEmpty() && !prefs.contains("secret")) throw new IllegalArgumentException("token_required");
            if (token.isEmpty() && !base.equals(HaAddress.normalize(prefs.getString("base", ""))))
                throw new IllegalArgumentException("token_server_changed");
            var edit = prefs.edit().putString("base", base).putBoolean("room_audio_enabled",true);
            if(CameraRelayService.running&&(!base.equals(prefs.getString("base",""))||!token.isEmpty()))
                stopService(new Intent(this,CameraRelayService.class));
            if (HaAddress.isHttp(base)) edit.putString(HTTP_CONSENT, base); else edit.remove(HTTP_CONSENT);
            if (!token.isEmpty()) edit.putString("secret", encrypt(token));
            edit.apply(); tokenInput.setText("");
            ((TextView) findViewById(R.id.token_note)).setText(R.string.token_saved);
            if (requestNotifications && Build.VERSION.SDK_INT >= 33 && !hasPermission(Manifest.permission.POST_NOTIFICATIONS))
                requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
            stopService(new Intent(this, AudioService.class));
            startForegroundService(new Intent(this, AudioService.class));
            return true;
        } catch (Exception e) {
            setupMessage.setText(AppLanguage.error(this, e));
            showSection("connection", true);
            return false;
        }
    }

    private void searchHomeAssistant() {
        stopDiscovery(); resultCount = 0; searchResults.removeAllViews();
        searchMessage.setText(R.string.search_running); searchButton.setText(R.string.search_cancel);
        discovery = new HaDiscovery(this, new HaDiscovery.Listener() {
            public void onFound(HaDiscoveryEntry entry) {
                resultCount++;
                Button result = new Button(MainActivity.this, null, 0, R.style.Action);
                result.setText(entry.name + "\n" + entry.base + "\n" + (HaAddress.isHttp(entry.base) ? getString(R.string.http_required) : "HTTPS"));
                searchResults.addView(result);
                searchMessage.setText(R.string.search_found);
                result.setOnClickListener(v -> {
                    stopDiscovery(); urlInput.setText(entry.base);
                    searchMessage.setText("");
                    setupMessage.setText(HaAddress.isHttp(entry.base) ? R.string.address_selected_http : R.string.address_selected);
                });
            }
            public void onFinished(String error) {
                discovery = null; searchButton.setText(R.string.search);
                searchMessage.setText(error == null ? (resultCount > 0 ? R.string.search_finished : R.string.search_empty)
                        : error.equals("discovery_failed_start") ? R.string.discovery_failed_start : R.string.discovery_unavailable);
            }
        });
        discovery.start();
    }

    private void stopDiscovery() {
        if (discovery != null) { discovery.cancel(); discovery = null; }
        if (searchButton != null) searchButton.setText(R.string.search);
    }

    /** Single consented camera upload service. No local preview/test screen. */
    private void initializeCameraSettings() {
        var prefs=getSharedPreferences(PREF,0);
        cameraLens=findViewById(R.id.camera_lens);
        initApproachSettings();
        CheckBox cameraOnConnect = findViewById(R.id.camera_on_connect);
        cameraOnConnect.setChecked(prefs.getBoolean(CAMERA_ON_CONNECT, false));
        cameraOnConnect.setOnCheckedChangeListener(
                (button, checked) -> prefs.edit().putBoolean(CAMERA_ON_CONNECT, checked).apply());
        cameraRefresh=findViewById(R.id.camera_refresh_rate);
        Spinner refreshSpinner=cameraRefresh;
        int[] seconds=CameraRefresh.options();
        ArrayList<String> labels=new ArrayList<>();
        int chosen=0,selected=CameraRefresh.normalize(
                prefs.getInt(CameraRefresh.KEY,CameraRefresh.DEFAULT));
        for(int i=0;i<seconds.length;i++){
            labels.add(getResources().getQuantityString(
                    R.plurals.camera_refresh_interval,seconds[i],seconds[i]));
            if(seconds[i]==selected)chosen=i;
        }
        refreshSpinner.setAdapter(BridgeChoices.create(this,labels));
        refreshSpinner.setSelection(chosen);
        refreshSpinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int pos,long id){
                if(prefs.getInt(CameraRefresh.KEY,CameraRefresh.DEFAULT)==seconds[pos])return;
                prefs.edit().putInt(CameraRefresh.KEY,seconds[pos]).apply();
                remoteWakeSetting("camera_refresh_seconds",seconds[pos]);
            }
        });
        ((CheckBox)findViewById(R.id.camera_motion)).setChecked(
                prefs.getBoolean("camera_motion",false));
        ((CheckBox)findViewById(R.id.camera_motion)).setOnCheckedChangeListener(
                (button,checked)->{
                    if(prefs.getBoolean("camera_motion",false)==checked)return;
                    prefs.edit().putBoolean("camera_motion",checked).apply();
                    remoteWakeSetting("camera_motion",checked);
                });
        try {
            availableCameras=new ArrayList<>(CameraPreviewController.lenses(this));
            ArrayList<String> devices=new ArrayList<>();
            String saved=prefs.getString("camera_lens_id","");
            String preferred=prefs.getString("camera_lens","auto");
            int chosenLens=0;
            for(int i=0;i<availableCameras.size();i++){
                CameraPreviewController.Lens lens=availableCameras.get(i);
                int name=lens.facing==CameraCharacteristics.LENS_FACING_FRONT?
                        R.string.camera_front:
                        lens.facing==CameraCharacteristics.LENS_FACING_BACK?
                        R.string.camera_rear:R.string.camera_external;
                devices.add(getString(name)+" · "+(i+1));
                if(("auto".equals(preferred)&&lens.id.equals(saved))||
                   ("front".equals(preferred)&&lens.facing==CameraCharacteristics.LENS_FACING_FRONT)||
                   ("back".equals(preferred)&&lens.facing==CameraCharacteristics.LENS_FACING_BACK))chosenLens=i;
            }
            cameraLens.setAdapter(BridgeChoices.create(this,devices));
            if(!devices.isEmpty() && saved.isEmpty())
                prefs.edit().putString("camera_lens_id",availableCameras.get(chosenLens).id).apply();
            if(!devices.isEmpty()) cameraLens.setSelection(chosenLens);
            cameraLens.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
                public void onNothingSelected(AdapterView<?> parent){}
                public void onItemSelected(AdapterView<?> parent,View view,int pos,long id){
                    if(pos>=0&&pos<availableCameras.size()){
                        CameraPreviewController.Lens chosen=availableCameras.get(pos);
                        String side=chosen.facing==CameraCharacteristics.LENS_FACING_FRONT?"front":
                            chosen.facing==CameraCharacteristics.LENS_FACING_BACK?"back":"auto";
                        String former=prefs.getString("camera_lens","auto");
                        if(!chosen.id.equals(prefs.getString("camera_lens_id","")))
                            prefs.edit().putString("camera_lens_id",chosen.id).apply();
                        if(!former.equals(side)){
                            prefs.edit().putString("camera_lens",side).apply();
                            remoteWakeSetting("camera_lens",side);
                        }
                    }
                }
            });
        }catch(Exception error) {
            availableCameras.clear();
            ((TextView)findViewById(R.id.camera_relay_status)).setText(R.string.camera_unavailable);
        }
        findViewById(R.id.camera_relay_start).setOnClickListener(v->requestCameraRelay());
        findViewById(R.id.camera_relay_stop).setOnClickListener(v->
                stopService(new Intent(this,CameraRelayService.class)));
    }

    private void initApproachSettings(){
        var prefs=getSharedPreferences(PREF,0);
        CheckBox enabled=findViewById(R.id.approach_enabled);
        enabled.setChecked(prefs.getBoolean(CameraApproach.ENABLED,false));
        enabled.setOnCheckedChangeListener((v,on)->{
            if(prefs.getBoolean(CameraApproach.ENABLED,false)==on)return;
            prefs.edit().putBoolean(CameraApproach.ENABLED,on).apply();
            remoteWakeSetting("camera_approach",on);
        });
        bindApproachChoice(R.id.approach_threshold,CameraApproach.THRESHOLD,new int[]{15,20,25,30,35,40,45,50,55,60},25,true);
        bindApproachChoice(R.id.approach_hold,CameraApproach.HOLD,new int[]{2,3,4,5,6,7,8,9,10},4,false);
    }
    private void bindApproachChoice(int view,String key,int[] values,int fallback,boolean percent){
        var prefs=getSharedPreferences(PREF,0);
        Spinner spinner=findViewById(view);ArrayList<String> labels=new ArrayList<>();int chosen=0;
        for(int i=0;i<values.length;i++){
            labels.add(percent?values[i]+" %":getResources().getQuantityString(R.plurals.approach_hold_interval,values[i],values[i]));
            if(values[i]==prefs.getInt(key,fallback))chosen=i;
        }
        spinner.setAdapter(BridgeChoices.create(this,labels));spinner.setSelection(chosen);
        spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int pos,long id){
                if(prefs.getInt(key,fallback)==values[pos])return;
                prefs.edit().putInt(key,values[pos]).apply();
                remoteWakeSetting(key,values[pos]);
            }
        });
    }
    private void requestCameraRelay() {
        if(CameraRelayService.running||availableCameras.isEmpty())return;
        if(!getSharedPreferences(PREF,0).contains("secret")){
            ((TextView)findViewById(R.id.camera_relay_status)).setText(R.string.camera_setup_required);
            showSection("connection",true);
            return;
        }
        if(checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED){
            pendingCameraStart=true;
            requestPermissions(new String[]{Manifest.permission.CAMERA},CAMERA_PERMISSION);
            return;
        }
        pendingCameraStart=false;
        try{
            startForegroundService(new Intent(this,CameraRelayService.class).setAction("start"));
            ((TextView)findViewById(R.id.camera_relay_status)).setText(R.string.camera_relay_starting);
        }catch(Exception failure){
            ((TextView)findViewById(R.id.camera_relay_status)).setText(R.string.camera_error);
        }
    }

    /** Keep the Android settings screen in sync with HA WebSocket/REST changes. */
    private void refreshManagedTabletSettingsUi(){
        var prefs=getSharedPreferences(PREF,0);
        CheckBox keep=findViewById(R.id.keepalive);
        boolean keepOn=prefs.getBoolean("keepalive_enabled",false);
        if(keep.isChecked()!=keepOn)keep.setChecked(keepOn);
        CheckBox motion=findViewById(R.id.camera_motion);
        boolean motionOn=prefs.getBoolean("camera_motion",false);
        if(motion.isChecked()!=motionOn)motion.setChecked(motionOn);
        CheckBox near=findViewById(R.id.approach_enabled);
        boolean nearOn=prefs.getBoolean(CameraApproach.ENABLED,false);
        if(near.isChecked()!=nearOn)near.setChecked(nearOn);
        Spinner follow=findViewById(R.id.native_followup_limit);
        int remote=prefs.getInt("native_followup_limit",-1);
        int desired=remote>=0?remote:prefs.getInt(FollowupPolicy.LOCAL_LIMIT,FollowupPolicy.DEFAULT_LOCAL_LIMIT);
        int[] limits={0,1,2,3,4,5,6,7,8,9,10,20,50,100,-1};
        for(int i=0;i<limits.length;i++)if(limits[i]==desired){
            if(follow.getSelectedItemPosition()!=i)follow.setSelection(i);
            break;
        }
        SeekBar wait=findViewById(R.id.native_followup_timeout_slider);
        int ms=FollowupPolicy.timeoutMs(prefs.getInt(FollowupPolicy.LOCAL_TIMEOUT_MS,FollowupPolicy.DEFAULT_TIMEOUT_MS));
        int progress=(ms-2000)/1000;
        if(wait.getProgress()!=progress)wait.setProgress(progress);
        Spinner refresh=findViewById(R.id.camera_refresh_rate);
        int[] refreshOptions=CameraRefresh.options();
        for(int i=0;i<refreshOptions.length;i++)if(refreshOptions[i]==prefs.getInt(CameraRefresh.KEY,CameraRefresh.DEFAULT)){
            if(refresh.getSelectedItemPosition()!=i)refresh.setSelection(i);
            break;
        }
        Spinner threshold=findViewById(R.id.approach_threshold);
        int[] thresholds={15,20,25,30,35,40,45,50,55,60};
        for(int i=0;i<thresholds.length;i++)if(thresholds[i]==prefs.getInt(CameraApproach.THRESHOLD,25)){
            if(threshold.getSelectedItemPosition()!=i)threshold.setSelection(i);
            break;
        }
        Spinner hold=findViewById(R.id.approach_hold);
        int[] holds={2,3,4,5,6,7,8,9,10};
        for(int i=0;i<holds.length;i++)if(holds[i]==prefs.getInt(CameraApproach.HOLD,4)){
            if(hold.getSelectedItemPosition()!=i)hold.setSelection(i);
            break;
        }
    }

    private void refreshStatus() {
        if(flowDiagnostics!=null)flowDiagnostics.refresh();
        refreshWakeConfigUi();
        refreshAudioOutputChoice();
        refreshManagedTabletSettingsUi();
        refreshBridgeOverview();
        ((TextView)findViewById(R.id.camera_main_status)).setText(CameraActivity.relayMessage(this));
        boolean cameraRunning=CameraRelayService.running;
        findViewById(R.id.camera_relay_start).setEnabled(!cameraRunning&&!availableCameras.isEmpty());
        findViewById(R.id.camera_relay_stop).setEnabled(cameraRunning);
        findViewById(R.id.status_camera).setEnabled(cameraRunning||!availableCameras.isEmpty());
        ((Button)findViewById(R.id.status_camera)).setText(cameraRunning?R.string.camera_relay_stop:R.string.quick_camera);
        ((Button)findViewById(R.id.status_wake)).setText(WakeWordService.running?R.string.wake_stop:R.string.quick_wake);
        findViewById(R.id.status_wake).setEnabled(true);
        boolean bridgeRunning=bridgeStartPending||AudioService.running||WakeWordService.running||CameraRelayService.running;
        ((Button)findViewById(R.id.status_connect)).setText(bridgeRunning?
            (AudioService.haConnected?R.string.quick_disconnect:R.string.quick_cancel_connection):R.string.quick_connect);
        ((Button)findViewById(R.id.connection_start)).setText(AudioService.running?R.string.connection_reconnect:R.string.connection_start);
        boolean busy=WakeWordService.running&&WakeWordService.status.startsWith("native_");
        findViewById(R.id.status_speak).setEnabled(!busy);
        findViewById(R.id.status_end_conversation).setEnabled(WakeWordService.running);
        cameraLens.setEnabled(!cameraRunning);
        ((TextView)findViewById(R.id.camera_relay_status)).setText(CameraActivity.relayMessage(this));
        int approachMessage=switch(CameraApproach.status){
            case "near"->R.string.approach_near;case "far"->R.string.approach_far;
            case "checking"->R.string.approach_checking;case "front_required"->R.string.approach_front;
            case "error"->R.string.approach_error;default->R.string.approach_off;
        };
        ((TextView)findViewById(R.id.approach_status)).setText(getString(approachMessage)+" · "+
            getString(R.string.approach_size,CameraApproach.facePercent)+
            ("error".equals(CameraApproach.delivery)?" · "+getString(R.string.approach_delivery_error):""));
        ((TextView)findViewById(R.id.status_room)).setText(
                getSharedPreferences(PREF,0).getString("wake_room_name","").isEmpty()?
                getString(R.string.not_checked):
                getSharedPreferences(PREF,0).getString("wake_room_name",""));
        BatteryManager battery=getSystemService(BatteryManager.class);
        int charge=battery==null?-1:battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        ((TextView)findViewById(R.id.status_battery)).setText(charge<0?
                getString(R.string.not_checked):charge+"%");
        ((TextView)findViewById(R.id.status_motion)).setText(
                getSharedPreferences(PREF,0).getBoolean("camera_motion",false)?
                R.string.status_motion_on:R.string.status_motion_off);
        ((TextView)findViewById(R.id.display_permission_status)).setText(
                Settings.System.canWrite(this)?R.string.settings_permission_granted:
                                             R.string.settings_permission_missing);

        String raw = AudioService.ui;
        String stage = raw;
        if (raw.contains("|") && !raw.startsWith("ready|") && !raw.startsWith("no_bluetooth|") && !raw.startsWith("connection_error|"))
            stage = raw.split("\\|", 3)[1];
        int title = R.string.status_stopped, description = R.string.status_stopped_help;
        if (raw.startsWith("ready|")) { title = R.string.status_ready; description = R.string.status_ready_help; }
        else if (raw.startsWith("no_bluetooth|")) { title = R.string.status_no_bluetooth; description = R.string.status_no_bluetooth_help; }
        else if (stage.equals("connecting")) { title = R.string.status_connecting; description = R.string.status_connecting_help; }
        else if (stage.equals("buffering")) { title = R.string.status_buffering; description = R.string.status_buffering_help; }
        else if (stage.equals("playing")) { title = R.string.status_playing; description = R.string.status_playing_help; }
        else if (stage.equals("done")) { title = R.string.status_done; description = R.string.status_done_help; }
        else if (stage.equals("cancelled")) { title = R.string.status_cancelled; description = R.string.status_done_help; }
        else if (stage.contains("error")) {
            title = R.string.status_error;
            description = stage.contains("route") || stage.contains("bluetooth") ? R.string.status_route_help
                    : stage.contains("auth") || stage.contains("credentials") ? R.string.status_auth_help : R.string.status_network_help;
        }
        ((TextView) findViewById(R.id.player_status)).setText(title);
        ((TextView) findViewById(R.id.player_description)).setText(raw.endsWith("|tablet")?R.string.output_using_tablet:raw.endsWith("|bluetooth")?R.string.output_using_bluetooth:description);
        boolean bluetooth = false;
        AudioManager audio = getSystemService(AudioManager.class);
        if (audio != null) for (AudioDeviceInfo device : audio.getDevices(AudioManager.GET_DEVICES_OUTPUTS))
            if (device.getType() == AudioDeviceInfo.TYPE_BLUETOOTH_A2DP) bluetooth = true;
        TextView bt = findViewById(R.id.bluetooth_status);
        bt.setText(bluetooth ? R.string.connected : R.string.not_connected);
        bt.setTextColor(getColor(bluetooth ? R.color.accent : R.color.muted));
        TextView ha = findViewById(R.id.ha_status);
        ha.setText(AudioService.haConnected ? R.string.connected : AudioService.running ? R.string.not_connected : R.string.not_checked);
        ha.setTextColor(getColor(AudioService.haConnected ? R.color.accent : R.color.muted));
        ((TextView) findViewById(R.id.diagnostics_text)).setText(raw + "\n" + AudioService.streamDiagnostics);
        String keepalive = AudioService.keepaliveStatus;
        int keepaliveText = keepalive.equals("active") ? R.string.keepalive_active : keepalive.equals("waiting")
                ? R.string.keepalive_waiting : keepalive.equals("starting") ? R.string.keepalive_starting
                : keepalive.equals("retrying") ? R.string.keepalive_retrying
                : keepalive.equals("error") ? R.string.keepalive_error : R.string.keepalive_off;
        ((TextView) findViewById(R.id.keepalive_status)).setText(keepaliveText);
        findViewById(R.id.player_stop).setEnabled(AudioService.running);
        findViewById(R.id.player_start).setEnabled(!AudioService.running);
        if(wakeStatus!=null&&!wakeDownloading){
            wakeStatus.setText(WakeWordService.running?WakeWordService.status:
                (WakeModelInstaller.installed(this)?getString(R.string.wake_ready)+" · "+getString(R.string.wake_stopped):
                    getString(R.string.wake_model_missing)));
            findViewById(R.id.wake_start).setEnabled(!WakeWordService.running&&
                (WakeModelInstaller.installed(this)||
                 "continuous".equals(getSharedPreferences(PREF,0).getString("native_voice_mode","wake"))));
            findViewById(R.id.wake_stop).setEnabled(WakeWordService.running);
            wakeChoice.setEnabled(true);
            wakeInstall.setEnabled(!WakeWordService.running);
        }
    }

    private void scanToken() {
        setupMessage.setText("");
        if (!getPackageManager().hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY)) { setupMessage.setText(R.string.no_camera); return; }
        ScanOptions options = new ScanOptions().setCaptureActivity(TokenScanActivity.class).setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                .setPrompt(getString(R.string.scan_prompt)).setBeepEnabled(false).setBarcodeImageEnabled(false).setOrientationLocked(false);
        options.addExtra(Intents.Scan.MISSING_CAMERA_PERMISSION_DIALOG_MESSAGE, getString(R.string.camera_permission));
        startActivityForResult(options.createScanIntent(this), SCAN_TOKEN);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != SCAN_TOKEN) return;
        showSection("connection", true);
        if (resultCode != RESULT_OK || data == null) { setupMessage.setText(R.string.scan_cancelled); return; }
        try {
            tokenInput.setText(TokenQr.parse(data.getStringExtra(Intents.Scan.RESULT)));
            setupMessage.setText(R.string.scan_success);
        } catch (IllegalArgumentException e) { setupMessage.setText(R.string.invalid_qr_token); }
    }

    @Override protected void onStart() {
        super.onStart(); handler.post(refresh);
        if (!didAutoSearch && urlInput.getText().toString().trim().isEmpty()) { didAutoSearch = true; searchHomeAssistant(); }
    }

    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        advanceBridgeStart();
    }

    @Override protected void onPause() {
        resumed = false;
        super.onPause();
    }

    @Override protected void onStop() {
        VoiceDiagnostics.checkpoint();
        handler.removeCallbacks(refresh);
        if (discovery != null) { stopDiscovery(); searchMessage.setText(R.string.search_stopped); }
        super.onStop();
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        state.putBoolean("bridge_start_pending", bridgeStartPending);
        state.putBoolean("bridge_permission_requested", bridgePermissionRequested);
        state.putBoolean("bridge_permission_in_progress", bridgePermissionInProgress);
        state.putBoolean("wake_after_download", wakeAfterDownload);
        state.putBoolean("pending_camera_start", pendingCameraStart);
        state.putBoolean("pending_wake_permission", pendingWakePermission);
        state.putBoolean("pending_native_question", pendingNativeQuestion);
        state.putString("setup_base", urlInput.getText().toString());
        state.putString(HTTP_CONSENT, allowHttp.isChecked() ? consentForAddress : "");
        state.putBoolean("did_auto_search", didAutoSearch);
        state.putString("visible_section", selectedSection);
        state.putBoolean("help_open", findViewById(R.id.help_details).getVisibility() == View.VISIBLE);
        state.putBoolean("diagnostics_open", findViewById(R.id.diagnostics_text).getVisibility() == View.VISIBLE);
        super.onSaveInstanceState(state);
    }

    // Preserve unsaved input across a language change only in memory, never in saved instance state.
    @Override public Object onRetainNonConfigurationInstance() { return tokenInput.getText().toString(); }
}
