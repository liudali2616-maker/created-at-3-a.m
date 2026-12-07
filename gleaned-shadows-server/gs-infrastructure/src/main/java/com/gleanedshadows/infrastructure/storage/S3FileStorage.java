package com.gleanedshadows.infrastructure.storage;

import com.gleanedshadows.application.novel.port.FileStorage;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.DefaultCredentialsProvider;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;

import java.net.URI;

/**
 * S3 兼容存储（MinIO / OSS / COS / TOS），开发默认不启用。
 */
public class S3FileStorage implements FileStorage {

    private final S3Client client;
    private final String bucket;

    public S3FileStorage(String endpoint, String region, String bucket,
                         String accessKey, String secretKey) {
        if (bucket == null || bucket.isBlank()) {
            throw new IllegalArgumentException("gs.storage.bucket 未配置");
        }
        this.bucket = bucket;
        var builder = S3Client.builder()
                .region(Region.of(region == null || region.isBlank() ? "us-east-1" : region))
                .serviceConfiguration(S3Configuration.builder().pathStyleAccessEnabled(true).build());
        if (endpoint != null && !endpoint.isBlank()) {
            builder.endpointOverride(URI.create(endpoint));
        }
        if (accessKey != null && !accessKey.isBlank() && secretKey != null && !secretKey.isBlank()) {
            builder.credentialsProvider(StaticCredentialsProvider.create(
                    AwsBasicCredentials.create(accessKey, secretKey)));
        } else {
            builder.credentialsProvider(DefaultCredentialsProvider.create());
        }
        this.client = builder.build();
    }

    @Override
    public void store(String fileKey, byte[] content) {
        client.putObject(PutObjectRequest.builder()
                .bucket(bucket)
                .key(objectKey(fileKey))
                .contentType("application/octet-stream")
                .build(), RequestBody.fromBytes(content));
    }

    @Override
    public byte[] read(String fileKey) {
        return client.getObjectAsBytes(GetObjectRequest.builder()
                        .bucket(bucket)
                        .key(objectKey(fileKey))
                        .build())
                .asByteArray();
    }

    @Override
    public void delete(String fileKey) {
        client.deleteObject(DeleteObjectRequest.builder()
                .bucket(bucket)
                .key(objectKey(fileKey))
                .build());
    }

    private String objectKey(String fileKey) {
        return "imports/" + fileKey + ".bin";
    }
}
