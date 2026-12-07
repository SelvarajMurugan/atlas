package com.samsung.atlas;
import org.junit.jupiter.api.Test;
import java.util.Set;
import static org.junit.jupiter.api.Assertions.*;
class AccessPolicyTest {
 @Test void mixedGraphDeniedUnlessAllReposGranted(){assertFalse(AccessPolicy.permits(Set.of("a"),Set.of("a","b")));assertTrue(AccessPolicy.permits(Set.of("a","b","c"),Set.of("a","b")));}
 @Test void noWildcardOrEmptyGraph(){assertFalse(AccessPolicy.permits(Set.of("*"),Set.of("a")));assertFalse(AccessPolicy.permits(Set.of(),Set.of()));}
}
