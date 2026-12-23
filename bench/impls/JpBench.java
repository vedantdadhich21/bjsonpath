import com.jayway.jsonpath.JsonPath;
import com.jayway.jsonpath.PathNotFoundException;
import com.jayway.jsonpath.DocumentContext;
import net.minidev.json.JSONArray;
import net.minidev.json.JSONValue;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

public class JpBench {
    public static void main(String[] args) {
        String q = args[0];
        try {
            String text = new String(Files.readAllBytes(Paths.get(args[1])), StandardCharsets.UTF_8);
            DocumentContext ctx = JsonPath.parse(text);
            JSONArray out = new JSONArray();
            try {
                Object res = ctx.read(q);
                if (res instanceof JSONArray) {
                    if (JsonPath.isPathDefinite(q)) {
                        out.add(res);
                    } else {
                        out = (JSONArray) res;
                    }
                } else if (res instanceof java.util.List) {
                    for (Object o : (java.util.List<?>) res) out.add(o);
                } else {
                    out.add(res);
                }
            } catch (PathNotFoundException e) {
                // no matches -> empty array
            }
            System.out.print(JSONValue.toJSONString(out));
        } catch (Throwable e) {
            System.err.println("error: " + e.getClass().getName() + ": " + e.getMessage());
            System.exit(2);
        }
    }
}
