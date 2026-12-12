package com.gleanedshadows.application.novel.port;

/**
 * 封面图片存储端口。name 为服务端生成的文件名（内容摘要 + 扩展名）。
 */
public interface CoverStorage {

    void store(String name, byte[] content);

    byte[] read(String name);
}
