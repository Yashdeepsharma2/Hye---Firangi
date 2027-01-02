package com.firangi.agent.ui.targets

import org.junit.Assert.*
import org.junit.Test

/** Pure identity comparisons only: no Android package visibility, UI or trust proof. */
class AppIdentityVerifierTest {
    private val baseline = AppIdentity("com.example.target", 12345, "a".repeat(64))

    @Test fun eachIdentityFieldIsRequiredForAMatch() {
        assertTrue(baseline.sameAs(AppIdentity("com.example.target", 12345, "a".repeat(64))))
        assertFalse(baseline.sameAs(AppIdentity("com.example.other", 12345, "a".repeat(64))))
        assertFalse(baseline.sameAs(AppIdentity("com.example.target", 12346, "a".repeat(64))))
        assertFalse(baseline.sameAs(AppIdentity("com.example.target", 12345, "b".repeat(64))))
    }

    @Test fun identityIsNotExposedByToString() {
        assertFalse(baseline.toString().contains(baseline.packageName))
        assertFalse(baseline.toString().contains(baseline.signerDigest))
        assertFalse(baseline.toString().contains(baseline.uid.toString()))
    }

    @Test fun packageNameValidationRejectsAmbiguousInput() {
        assertTrue(AppIdentityVerifier.validPackage("com.example.target"))
        assertFalse(AppIdentityVerifier.validPackage("com.example.target\n"))
        assertFalse(AppIdentityVerifier.validPackage("com.example..target"))
        assertFalse(AppIdentityVerifier.validPackage("com.example.target/other"))
        assertFalse(AppIdentityVerifier.validPackage("com.example.target\u202E"))
        assertFalse(AppIdentityVerifier.validPackage("com.example. target"))
        assertFalse(AppIdentityVerifier.validPackage("a".repeat(201)))
    }
}
