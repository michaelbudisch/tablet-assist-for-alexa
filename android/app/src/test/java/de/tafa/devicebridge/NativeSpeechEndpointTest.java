package de.tafa.devicebridge;

import org.junit.Test;
import static org.junit.Assert.*;

public class NativeSpeechEndpointTest {
    private static short[] frame(int value){
        short[] a=new short[320];
        java.util.Arrays.fill(a,(short)value);
        return a;
    }
    @Test public void emptyMicStopsWithoutInventingWords(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,8000);
        for(int i=0;i<399;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(0),320));
        assertEquals(NativeSpeechEndpoint.Decision.EMPTY,vad.feed(frame(0),320));
        assertFalse(vad.hasSpeech());
    }
    @Test public void speechWithThinkingPauseIsNotCutOff(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,8000);
        for(int i=0;i<20;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(1500),320));
        for(int i=0;i<50;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(0),320));
        for(int i=0;i<20;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(1500),320));
        for(int i=0;i<84;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(0),320));
        assertEquals(NativeSpeechEndpoint.Decision.END,vad.feed(frame(0),320));
        assertTrue(vad.hasSpeech());
    }
    @Test public void followupStopsAfterThreeSecondsOfSilence(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,3000,true);
        for(int i=0;i<149;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(0),320));
        assertEquals(NativeSpeechEndpoint.Decision.EMPTY,vad.feed(frame(0),320));
        assertFalse(vad.hasSpeech());
    }
    @Test public void quietBackgroundNoiseDoesNotBecomeSpeechInFollowup(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,3000,true);
        for(int i=0;i<149;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(250),320));
        assertEquals(NativeSpeechEndpoint.Decision.EMPTY,vad.feed(frame(250),320));
    }
    @Test public void fullSpokenAnnouncementCanExceedTenSeconds(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,3000,true);
        for(int i=0;i<1249;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(1800),320));
        assertEquals(NativeSpeechEndpoint.Decision.LIMIT,vad.feed(frame(1800),320));
    }
    @Test public void quietButClearFollowupSpeechIsRecognized(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,6000,true);
        // 300 PCM units were rejected by the former follow-up threshold of 0.011.
        for(int i=0;i<25;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(300),320));
        assertTrue(vad.hasSpeech());
        for(int i=0;i<84;i++)assertEquals(NativeSpeechEndpoint.Decision.CONTINUE,vad.feed(frame(0),320));
        assertEquals(NativeSpeechEndpoint.Decision.END,vad.feed(frame(0),320));
    }
    @Test public void noSpeechShouldAbortPipelineBeforeWhisper(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,3000,true);
        assertTrue(vad.shouldAbort(NativeSpeechEndpoint.Decision.EMPTY));
        assertTrue(vad.shouldAbort(NativeSpeechEndpoint.Decision.LIMIT));
        for(int i=0;i<15;i++)vad.feed(frame(1700),320);
        assertFalse(vad.shouldAbort(NativeSpeechEndpoint.Decision.LIMIT));
    }
    @Test public void maxDurationTerminatesContinuousInput(){
        NativeSpeechEndpoint vad=new NativeSpeechEndpoint(1700,8000);
        for(int i=0;i<1249;i++)vad.feed(frame(2000),320);
        assertEquals(NativeSpeechEndpoint.Decision.LIMIT,vad.feed(frame(2000),320));
    }
}