package com.gleanedshadows.infrastructure.imports;

import com.gleanedshadows.application.novel.port.DecodedText;
import com.gleanedshadows.application.novel.port.TextEncodingDetector;
import org.mozilla.universalchardet.UniversalDetector;
import org.springframework.stereotype.Component;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;

/**
 * 编码识别：BOM 优先，其次 juniversalchardet，最后按 UTF-8 / GB18030 严格解码兜底。
 */
@Component
public class JuniversalChardetTextEncodingDetector implements TextEncodingDetector {

    private static final byte[] UTF8_BOM = {(byte) 0xEF, (byte) 0xBB, (byte) 0xBF};

    @Override
    public DecodedText decode(byte[] bytes) {
        if (bytes == null || bytes.length == 0) {
            return new DecodedText("", "UTF-8");
        }
        if (startsWith(bytes, UTF8_BOM)) {
            return new DecodedText(new String(bytes, 3, bytes.length - 3,
                    StandardCharsets.UTF_8), "UTF-8");
        }
        if (bytes.length >= 2 && (bytes[0] & 0xFF) == 0xFF && (bytes[1] & 0xFF) == 0xFE) {
            return new DecodedText(new String(bytes, 2, bytes.length - 2,
                    StandardCharsets.UTF_16LE), "UTF-16LE");
        }
        if (bytes.length >= 2 && (bytes[0] & 0xFF) == 0xFE && (bytes[1] & 0xFF) == 0xFF) {
            return new DecodedText(new String(bytes, 2, bytes.length - 2,
                    StandardCharsets.UTF_16BE), "UTF-16BE");
        }

        String candidate = normalize(detect(bytes));
        if (candidate != null) {
            DecodedText decoded = strictDecode(bytes, candidate);
            if (decoded != null) {
                return decoded;
            }
        }
        for (String fallback : List.of("UTF-8", "GB18030")) {
            DecodedText decoded = strictDecode(bytes, fallback);
            if (decoded != null) {
                return decoded;
            }
        }
        String encoding = candidate == null ? "UTF-8" : candidate;
        return new DecodedText(new String(bytes, Charset.forName(encoding)), encoding);
    }

    private String detect(byte[] bytes) {
        UniversalDetector detector = new UniversalDetector(null);
        detector.handleData(bytes, 0, bytes.length);
        detector.dataEnd();
        return detector.getDetectedCharset();
    }

    private String normalize(String detected) {
        if (detected == null || detected.isBlank()) {
            return null;
        }
        String normalized = detected.toUpperCase(Locale.ROOT).replace("-", "").replace("_", "");
        if (normalized.startsWith("GB") || normalized.equals("WINDOWS936")
                || normalized.equals("WINDOWS20936")) {
            return "GB18030";
        }
        if (normalized.startsWith("UTF8")) {
            return "UTF-8";
        }
        if (normalized.startsWith("UTF16LE")) {
            return "UTF-16LE";
        }
        if (normalized.startsWith("UTF16BE")) {
            return "UTF-16BE";
        }
        if (normalized.startsWith("UTF16")) {
            return "UTF-16";
        }
        if (normalized.startsWith("BIG5")) {
            return "Big5";
        }
        if (normalized.startsWith("SHIFTJIS") || normalized.equals("SJIS")) {
            return "Shift_JIS";
        }
        if (normalized.startsWith("EUCJP")) {
            return "EUC-JP";
        }
        if (normalized.contains("8859") || normalized.contains("1252")
                || normalized.contains("1251")) {
            return null;
        }
        return detected;
    }

    private DecodedText strictDecode(byte[] bytes, String encoding) {
        Charset charset;
        try {
            charset = Charset.forName(encoding);
        } catch (RuntimeException exception) {
            return null;
        }
        CharsetDecoder decoder = charset.newDecoder()
                .onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT);
        try {
            String text = decoder.decode(ByteBuffer.wrap(bytes)).toString();
            if (text.indexOf('\uFFFD') >= 0) {
                return null;
            }
            return new DecodedText(text, encoding);
        } catch (CharacterCodingException exception) {
            return null;
        }
    }

    private boolean startsWith(byte[] bytes, byte[] prefix) {
        if (bytes.length < prefix.length) {
            return false;
        }
        for (int i = 0; i < prefix.length; i++) {
            if (bytes[i] != prefix[i]) {
                return false;
            }
        }
        return true;
    }
}
