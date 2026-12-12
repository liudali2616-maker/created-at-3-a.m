package com.gleanedshadows.application.identity;

import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 创作入口一次性票据：小程序登录态换取短期票据，管理端凭票换取创作身份。
 * 进程内存储即可，票据 5 分钟有效且只能使用一次。
 */
@Component
public class CreatorTicketStore {

    private static final long TTL_MILLIS = 5 * 60 * 1000L;

    private final Map<String, Ticket> tickets = new ConcurrentHashMap<>();

    public String issue(long memberId) {
        purgeExpired();
        String ticket = UUID.randomUUID().toString().replace("-", "");
        tickets.put(ticket, new Ticket(memberId, System.currentTimeMillis() + TTL_MILLIS));
        return ticket;
    }

    public Optional<Long> consume(String ticket) {
        if (ticket == null || ticket.isBlank()) {
            return Optional.empty();
        }
        Ticket found = tickets.remove(ticket.trim());
        if (found == null || found.expireAt() < System.currentTimeMillis()) {
            return Optional.empty();
        }
        return Optional.of(found.memberId());
    }

    private void purgeExpired() {
        long now = System.currentTimeMillis();
        tickets.entrySet().removeIf(entry -> entry.getValue().expireAt() < now);
    }

    private record Ticket(long memberId, long expireAt) {
    }
}
