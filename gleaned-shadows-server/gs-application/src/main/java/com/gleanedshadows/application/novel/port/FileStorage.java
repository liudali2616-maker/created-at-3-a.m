package com.gleanedshadows.application.novel.port;

/**
 * 导入原文存储端口。fileKey 为服务端生成的 SHA-256，可安全用作对象键。
 */
public interface FileStorage {

    void store(String fileKey, byte[] content);

    byte[] read(String fileKey);

    void delete(String fileKey);
}
