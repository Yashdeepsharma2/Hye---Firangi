package org.junit

/** Minimal host-only shim; not the JUnit runner or Android runtime. */
@Target(AnnotationTarget.FUNCTION)
annotation class Test

object Assert {
    @JvmStatic fun assertTrue(value: Boolean) { check(value) }
    @JvmStatic fun assertFalse(value: Boolean) { check(!value) }
    @JvmStatic fun assertNull(value: Any?) { check(value == null) }
    @JvmStatic fun assertEquals(expected: Any?, actual: Any?) { check(expected == actual) }
}
