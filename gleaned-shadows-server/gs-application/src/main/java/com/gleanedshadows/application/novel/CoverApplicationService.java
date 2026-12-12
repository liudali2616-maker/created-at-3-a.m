package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.port.CoverStorage;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.regex.Pattern;

/**
 * 封面上传与读取：只接受 JPG / PNG / GIF / WEBP，单张不超过 2MB。
 */
@Service
public class CoverApplicationService {

    private static final int MAX_BYTES = 2 * 1024 * 1024;
    private static final Pattern NAME_PATTERN =
            Pattern.compile("^[0-9a-f]{64}\\.(jpg|png|gif|webp)$");

    private final CoverStorage coverStorage;

    public CoverApplicationService(CoverStorage coverStorage) {
        this.coverStorage = coverStorage;
    }

    /**
     * 保存封面并返回可用于 &lt;img&gt; 的相对地址。
     */
    public String upload(byte[] content) {
        if (content == null || content.length == 0) {
            throw new BizException(ErrorCode.BAD_REQUEST, "请选择要上传的图片", null);
        }
        if (content.length > MAX_BYTES) {
            throw new BizException(ErrorCode.BAD_REQUEST, "封面不能超过 2MB，请压缩后再上传", null);
        }
        String extension = detectExtension(content);
        String name = sha256(content) + "." + extension;
        coverStorage.store(name, content);
        return "/api/v1/covers/" + name;
    }

    public CoverFile load(String name) {
        if (name == null || !NAME_PATTERN.matcher(name).matches()) {
            throw new BizException(ErrorCode.NOT_FOUND, "封面不存在", null);
        }
        byte[] content = coverStorage.read(name);
        if (content == null || content.length == 0) {
            throw new BizException(ErrorCode.NOT_FOUND, "封面不存在", null);
        }
        return new CoverFile(content, contentType(name.substring(name.lastIndexOf('.') + 1)));
    }

    private String detectExtension(byte[] content) {
        if (startsWith(content, 0x89, 0x50, 0x4E, 0x47)) {
            return "png";
        }
        if (startsWith(content, 0xFF, 0xD8, 0xFF)) {
            return "jpg";
        }
        if (startsWith(content, 0x47, 0x49, 0x46, 0x38)) {
            return "gif";
        }
        if (content.length > 12 && startsWith(content, 0x52, 0x49, 0x46, 0x46)
                && new String(content, 8, 4, StandardCharsets.US_ASCII).equals("WEBP")) {
            return "webp";
        }
        throw new BizException(ErrorCode.BAD_REQUEST, "仅支持 JPG / PNG / GIF / WEBP 图片", null);
    }

    private String contentType(String extension) {
        return switch (extension) {
            case "png" -> "image/png";
            case "gif" -> "image/gif";
            case "webp" -> "image/webp";
            default -> "image/jpeg";
        };
    }

    private boolean startsWith(byte[] content, int... prefix) {
        if (content.length < prefix.length) {
            return false;
        }
        for (int i = 0; i < prefix.length; i++) {
            if ((content[i] & 0xFF) != prefix[i]) {
                return false;
            }
        }
        return true;
    }

    private String sha256(byte[] content) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(content));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 不可用", exception);
        }
    }

    public record CoverFile(byte[] content, String contentType) {
    }
}
