package de.tafa.devicebridge;

import org.json.JSONArray;
import org.json.JSONObject;

/** Only an explicit German yes/no utterance; never send audio or text to HA. */
final class AutomationAnswer {
    static final String GRAMMAR="[\"ja\",\"ja bitte\",\"nein\",\"nein danke\",\"[unk]\"]";
    static String classify(String text){
        return switch(text){
            case "ja", "ja bitte" -> "yes";
            case "nein", "nein danke" -> "no";
            default -> "no_reply";
        };
    }
    static String parse(String raw){
        try{
            JSONObject result=new JSONObject(raw);
            String text=result.optString("text","").trim();
            String decision=classify(text);
            if("no_reply".equals(decision))return decision;
            JSONArray words=result.optJSONArray("result");
            if(words==null||words.length()!=text.split(" ").length)return "no_reply";
            for(int i=0;i<words.length();i++){
                JSONObject word=words.getJSONObject(i);
                if(!word.optString("word").equals(text.split(" ")[i])||
                    word.optDouble("conf",0)<.80)return "no_reply";
            }
            return decision;
        }catch(Exception e){return "no_reply";}
    }
    private AutomationAnswer(){}
}
