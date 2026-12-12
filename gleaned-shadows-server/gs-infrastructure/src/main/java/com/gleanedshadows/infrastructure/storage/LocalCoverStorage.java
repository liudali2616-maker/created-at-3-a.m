package com.gleanedshadows.infrastructure.storage;

import com.gleanedshadows.application.novel.port.CoverStorage;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.regex.Pattern;

/**
 * 封面本地磁盘实现：root/covers/ab/abcdef....jpg，文件名只允许摘要 + 图片扩展名。
 */
public class LocalCoverStorage implements CoverStorage {

    private static final Pattern NAME_PATTERN =
            Pattern.compile("^[0-9a-f]{64}\\.(jpg|png|gif|webp)$");

    private final Path root;

    public LocalCoverStorage(String root) {
        this.root = Paths.get(root).toAbsolutePath().normalize().resolve("covers");
    }

    @Override
    public void store(String name, byte[] content) {
        Path target = resolve(name);
        try {
            Files.createDirectories(target.getParent());
            Path temp = Files.createTempFile(target.getParent(), "cover", ".tmp");
            Files.write(temp, content);
            Files.move(temp, target, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.ATOMIC_MOVE);
        } catch (IOException exception) {
            throw new UncheckedIOException("写入封面失败", exception);
        }
    }

    @Override
    public byte[] read(String name) {
        Path target = resolve(name);
        try {
            if (!Files.exists(target)) {
                return null;
            }
            return Files.readAllBytes(target);
        } catch (IOException exception) {
            throw new UncheckedIOException("读取封面失败", exception);
        }
    }

    private Path resolve(String name) {
        if (name == null || !NAME_PATTERN.matcher(name).matches()) {
            throw new IllegalArgumentException("非法封面文件名");
        }
        return root.resolve(name.substring(0, 2)).resolve(name);
    }
}
