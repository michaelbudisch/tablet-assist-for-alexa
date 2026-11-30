package de.tafa.devicebridge;
import org.junit.Test;
import static org.junit.Assert.*;

public class FollowupPolicyTest {
    @Test public void intelligentFollowupsDefaultToThreeInvitedTurns(){
        int limit=FollowupPolicy.effectiveLimit(FollowupPolicy.DEFAULT_LOCAL_LIMIT,-1);
        assertEquals(3,limit);
        assertTrue(FollowupPolicy.shouldContinue(true,true,0,limit));
        assertTrue(FollowupPolicy.shouldContinue(true,true,1,limit));
        assertTrue(FollowupPolicy.shouldContinue(true,true,2,limit));
        assertFalse(FollowupPolicy.shouldContinue(true,true,3,limit));
        assertFalse(FollowupPolicy.shouldContinue(true,false,0,limit));
        assertEquals(0,FollowupPolicy.effectiveLimit(0,-1)); // explicit off survives
        assertEquals(1,FollowupPolicy.effectiveLimit(limit,1)); // HA ceiling
    }
    @Test public void explicitOffAndLegacyFiniteLimits(){
        assertEquals(0,FollowupPolicy.effectiveLimit(0,-1));
        assertFalse(FollowupPolicy.shouldContinue(true,true,0,0));
        for(int n=1;n<=10;n++){
            assertTrue(FollowupPolicy.shouldContinue(true,true,n-1,n));
            assertFalse(FollowupPolicy.shouldContinue(true,true,n,n));
        }
    }
    @Test public void optInUnlimitedUntilSilenceOrError(){
        assertEquals(-1,FollowupPolicy.localLimit(-1));
        assertEquals(-1,FollowupPolicy.effectiveLimit(-1,-1));
        assertTrue(FollowupPolicy.shouldContinue(true,true,1000,-1));
        assertFalse(FollowupPolicy.shouldContinue(false,true,0,-1));
        assertFalse(FollowupPolicy.shouldContinue(true,true,-1,-1));
    }
    @Test public void centralHomeAssistantLimitOverridesLocalLegacySetting(){
        assertEquals(2,FollowupPolicy.effectiveLimit(20,2));
        assertEquals(20,FollowupPolicy.effectiveLimit(20,-1));
        assertEquals(100,FollowupPolicy.effectiveLimit(-1,100));
        assertEquals(0,FollowupPolicy.effectiveLimit(-1,0));
        assertEquals(3,FollowupPolicy.effectiveLimit(0,3)); // central HA can enable
        assertEquals(0,FollowupPolicy.effectiveLimit(9,0)); // central HA can disable
        assertFalse(FollowupPolicy.shouldContinue(true,true,2,
            FollowupPolicy.effectiveLimit(-1,2)));
    }
    @Test public void completedAnswerDoesNotOpenWithoutInvitation(){
        assertFalse(FollowupPolicy.shouldContinue(true,false,0,4));
        assertFalse(FollowupPolicy.shouldContinue(true,false,0,-1));
    }
    @Test public void followupWindowIsBounded(){
        assertEquals(2000,FollowupPolicy.timeoutMs(100));
        assertEquals(6000,FollowupPolicy.timeoutMs(FollowupPolicy.DEFAULT_TIMEOUT_MS));
        assertEquals(6000,FollowupPolicy.timeoutMs(60000));
    }
    @Test public void invalidValuesCannotEnableUnlimited(){
        assertEquals(0,FollowupPolicy.localLimit(-20));
        assertEquals(100,FollowupPolicy.localLimit(Integer.MAX_VALUE));
        assertFalse(FollowupPolicy.shouldContinue(true,true,100,100));
    }
}
