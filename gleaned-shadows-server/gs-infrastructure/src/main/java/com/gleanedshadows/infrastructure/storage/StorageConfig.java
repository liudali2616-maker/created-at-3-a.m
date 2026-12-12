package com.gleanedshadows.infrastructure.storage;

import com.gleanedshadows.application.novel.port.CoverStorage;
import com.gleanedshadows.application.novel.port.FileStorage;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class StorageConfig {

    @Bean
    public FileStorage fileStorage(
            @Value("${gs.storage.type:local}") String type,
            @Value("${gs.storage.local-root:./data/uploads}") String localRoot,
            @Value("${gs.storage.endpoint:}") String endpoint,
            @Value("${gs.storage.region:us-east-1}") String region,
            @Value("${gs.storage.bucket:}") String bucket,
            @Value("${gs.storage.access-key:}") String accessKey,
            @Value("${gs.storage.secret-key:}") String secretKey) {
        if ("s3".equalsIgnoreCase(type)) {
            return new S3FileStorage(endpoint, region, bucket, accessKey, secretKey);
        }
        return new LocalFileStorage(localRoot);
    }

    /**
     * 封面走本地磁盘（与导入原文同根目录），再通过接口对外提供访问。
     */
    @Bean
    public CoverStorage coverStorage(@Value("${gs.storage.local-root:./data/uploads}") String localRoot) {
        return new LocalCoverStorage(localRoot);
    }
}
