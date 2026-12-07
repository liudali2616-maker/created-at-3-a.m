package com.gleanedshadows.interfaces.config;

import org.springframework.boot.jackson.autoconfigure.JsonMapperBuilderCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import tools.jackson.core.JacksonException;
import tools.jackson.core.JsonGenerator;
import tools.jackson.databind.BeanProperty;
import tools.jackson.databind.SerializationContext;
import tools.jackson.databind.ValueSerializer;
import tools.jackson.databind.module.SimpleModule;
import tools.jackson.databind.ser.std.StdSerializer;

/**
 * Jackson 序列化配置。
 *
 * <p>雪花 ID 为 19 位 Long，超出 JavaScript Number 安全整数范围（2^53-1），
 * 直接以数字返回会在前端被四舍五入。这里把「id」或以「Id」结尾的 Long 属性
 * 序列化为字符串，其余 Long（字数、阅读数等统计值）仍保持数字。</p>
 */
@Configuration
public class JacksonConfig {

    @Bean
    public JsonMapperBuilderCustomizer longIdToStringCustomizer() {
        return builder -> {
            SimpleModule module = new SimpleModule("gs-long-id-to-string");
            module.addSerializer(Long.class, new LongIdSerializer(null));
            module.addSerializer(Long.TYPE, new LongIdSerializer(null));
            builder.addModule(module);
        };
    }

    /**
     * 按属性名判断是否为 ID：仅 id / xxxId 输出字符串。
     */
    static final class LongIdSerializer extends StdSerializer<Long> {

        private final Boolean asString;

        LongIdSerializer(Boolean asString) {
            super(Long.class);
            this.asString = asString;
        }

        @Override
        public ValueSerializer<?> createContextual(SerializationContext ctxt, BeanProperty property) {
            String name = property == null ? null : property.getName();
            return new LongIdSerializer(isIdName(name));
        }

        private static boolean isIdName(String name) {
            return "id".equals(name) || (name != null && name.endsWith("Id"));
        }

        @Override
        public void serialize(Long value, JsonGenerator gen, SerializationContext ctxt)
                throws JacksonException {
            if (value == null) {
                gen.writeNull();
                return;
            }
            if (Boolean.TRUE.equals(asString)) {
                gen.writeString(value.toString());
            } else {
                gen.writeNumber(value.longValue());
            }
        }
    }
}
