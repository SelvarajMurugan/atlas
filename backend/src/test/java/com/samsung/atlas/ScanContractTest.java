package com.samsung.atlas;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class ScanContractTest {
 @Test void rejectsNonSyntheticOrInvalid(){assertThrows(IllegalArgumentException.class,()->ScanService.validate(new ObjectMapper().readTree("{\"dataMode\":\"LIVE\"}")));}
 @Test void rejectsDanglingGraph(){assertThrows(IllegalArgumentException.class,()->ScanService.validate(new ObjectMapper().readTree("{\"dataMode\":\"SYNTHETIC\",\"snapshotId\":\"aaaaaaaaaaaaaaaaaaaaaaaa\",\"repos\":[{}],\"nodes\":[],\"edges\":[{\"id\":\"bad\",\"source\":\"a\",\"target\":\"b\"}],\"sources\":{}}")));}
}
