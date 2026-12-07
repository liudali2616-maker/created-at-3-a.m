package com.gleanedshadows.application.novel.port;

/**
 * 解码结果：统一换行与去 BOM 由分章器负责，这里只保证字符正确。
 */
public record DecodedText(String text, String encoding) {
}
