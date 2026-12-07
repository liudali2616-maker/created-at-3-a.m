package com.gleanedshadows.infrastructure.persistence.converter;

import java.util.ArrayList;
import java.util.List;

/**
 * 标签与 JSON 数组字符串互转，避免为简单字段引入序列化框架。
 */
public final class TagCodec {

    private TagCodec() {
    }

    public static String encode(List<String> tags) {
        if (tags == null || tags.isEmpty()) {
            return "[]";
        }
        StringBuilder builder = new StringBuilder("[");
        for (int i = 0; i < tags.size(); i++) {
            if (i > 0) {
                builder.append(',');
            }
            builder.append('"')
                    .append(tags.get(i).replace("\\", "\\\\").replace("\"", "\\\""))
                    .append('"');
        }
        return builder.append(']').toString();
    }

    public static List<String> decode(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        List<String> tags = new ArrayList<>();
        int index = 0;
        while (index < json.length()) {
            int quote = json.indexOf('"', index);
            if (quote < 0) {
                break;
            }
            StringBuilder value = new StringBuilder();
            index = quote + 1;
            while (index < json.length()) {
                char current = json.charAt(index);
                if (current == '\\' && index + 1 < json.length()) {
                    value.append(json.charAt(index + 1));
                    index += 2;
                    continue;
                }
                if (current == '"') {
                    index++;
                    break;
                }
                value.append(current);
                index++;
            }
            tags.add(value.toString());
        }
        return List.copyOf(tags);
    }
}
