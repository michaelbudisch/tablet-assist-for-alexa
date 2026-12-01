package de.tafa.devicebridge;

import org.junit.Test;
import static org.junit.Assert.assertEquals;

public class AutomationAnswerTest {
    @Test public void acceptsOnlyExplicitAnswers(){
        assertEquals("yes", AutomationAnswer.classify("ja"));
        assertEquals("yes", AutomationAnswer.classify("ja bitte"));
        assertEquals("no", AutomationAnswer.classify("nein danke"));
        assertEquals("no_reply", AutomationAnswer.classify("ja nein"));
        assertEquals("no_reply", AutomationAnswer.classify("[unk] ja"));
        assertEquals("no_reply", AutomationAnswer.classify("nicht ja"));
        assertEquals("no_reply", AutomationAnswer.classify(""));
    }
}
