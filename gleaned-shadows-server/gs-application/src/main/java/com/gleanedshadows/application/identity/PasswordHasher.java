package com.gleanedshadows.application.identity;

public interface PasswordHasher {

    boolean matches(String rawPassword, String encodedPassword);

    String encode(String rawPassword);
}
