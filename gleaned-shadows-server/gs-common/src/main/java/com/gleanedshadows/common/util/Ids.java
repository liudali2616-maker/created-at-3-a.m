package com.gleanedshadows.common.util;

/**
 * 雪花 ID 生成器，供领域/应用层在写库前拿到主键。
 * 通过 GS_WORKER_ID 或主机名区分节点，避免多实例重复。
 */
public final class Ids {

    private static final long EPOCH = 1704067200000L;
    private static final long WORKER_ID_BITS = 10L;
    private static final long SEQUENCE_BITS = 12L;
    private static final long MAX_WORKER_ID = ~(-1L << WORKER_ID_BITS);
    private static final long MAX_SEQUENCE = ~(-1L << SEQUENCE_BITS);
    private static final long WORKER_ID_SHIFT = SEQUENCE_BITS;
    private static final long TIMESTAMP_SHIFT = SEQUENCE_BITS + WORKER_ID_BITS;

    private static final long WORKER_ID = resolveWorkerId();
    private static long lastTimestamp = -1L;
    private static long sequence = 0L;

    private Ids() {
    }

    public static synchronized long nextId() {
        long timestamp = System.currentTimeMillis();
        if (timestamp < lastTimestamp) {
            timestamp = lastTimestamp;
        }
        if (timestamp == lastTimestamp) {
            sequence = (sequence + 1) & MAX_SEQUENCE;
            if (sequence == 0) {
                timestamp = waitNextMillis(lastTimestamp);
            }
        } else {
            sequence = 0L;
        }
        lastTimestamp = timestamp;
        return ((timestamp - EPOCH) << TIMESTAMP_SHIFT)
                | (WORKER_ID << WORKER_ID_SHIFT)
                | sequence;
    }

    private static long waitNextMillis(long last) {
        long timestamp = System.currentTimeMillis();
        while (timestamp <= last) {
            timestamp = System.currentTimeMillis();
        }
        return timestamp;
    }

    private static long resolveWorkerId() {
        String configured = System.getenv("GS_WORKER_ID");
        if (configured != null && !configured.isBlank()) {
            try {
                return Math.floorMod(Long.parseLong(configured.trim()), MAX_WORKER_ID + 1);
            } catch (NumberFormatException ignored) {
                // 回退到主机名哈希
            }
        }
        try {
            String host = java.net.InetAddress.getLocalHost().getHostName();
            return Math.floorMod((long) host.hashCode(), MAX_WORKER_ID + 1);
        } catch (Exception ignored) {
            return 0L;
        }
    }
}
