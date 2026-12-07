package com.gleanedshadows.application.novel.port;

/**
 * 文本编码识别端口，实现位于基础设施层。
 */
public interface TextEncodingDetector {

    DecodedText decode(byte[] bytes);
}
