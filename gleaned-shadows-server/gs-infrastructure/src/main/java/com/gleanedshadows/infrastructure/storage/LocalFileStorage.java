package com.gleanedshadows.infrastructure.storage;

import com.gleanedshadows.application.novel.port.FileStorage;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.regex.Pattern;

/**
 * 本地磁盘实现：root/import/ab/abcdef...bin，fileKey 只允许 SHA-256 十六进制。
 */
public class LocalFileStorage implements FileStorage {

    private static final Pattern FILE_KEY_PATTERN = Pattern.compile("^[0-9a-f]{64}$");

    private final Path root;

    public LocalFileStorage(String root) {
        this.root = Paths.get(root).toAbsolutePath().normalize();
    }

    @Override
    public void store(String fileKey, byte[] content) {
        Path target = resolve(fileKey);
        try {
            Files.createDirectories(target.getParent());
            Path temp = Files.createTempFile(target.getParent(), fileKey, ".tmp");
            Files.write(temp, content);
            Files.move(temp, target, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.ATOMIC_MOVE);
        } catch (IOException exception) {
            throw new UncheckedIOException("写入导入原文失败", exception);
        }
    }

    @Override
    public byte[] read(String fileKey) {
        Path target = resolve(fileKey);
        try {
            return Files.readAllBytes(target);
        } catch (IOException exception) {
            throw new UncheckedIOException("读取导入原文失败", exception);
        }
    }

    @Override
    public void delete(String fileKey) {
        try {
            Files.deleteIfExists(resolve(fileKey));
        } catch (IOException exception) {
            throw new UncheckedIOException("删除导入原文失败", exception);
        }
    }

    private Path resolve(String fileKey) {
        if (fileKey == null || !FILE_KEY_PATTERN.matcher(fileKey).matches()) {
            throw new IllegalArgumentException("非法 fileKey");
        }
        return root.resolve("import").resolve(fileKey.substring(0, 2))
                .resolve(fileKey + ".bin");
    }
}
