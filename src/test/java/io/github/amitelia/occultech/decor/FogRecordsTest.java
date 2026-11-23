package io.github.amitelia.occultech.decor;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

class FogRecordsTest {

    @Test
    void roundTrips() {
        List<FogRecords.Fogger> foggers = List.of(new FogRecords.Fogger(10, -60, -3, "violet", "north", "cycle"),
            new FogRecords.Fogger(-30000000, 319, 29999999, "party", "east", "off"));
        assertEquals(foggers, FogRecords.decode(FogRecords.encode(foggers)));
    }

    @Test
    void dropsBrokenEntriesAndKeepsTheRest() {
        List<FogRecords.Fogger> foggers = FogRecords.decode(
            "1,2,3,red,south,cycle;x,2,3,red,south,cycle;4,5,6,plaid,south,cycle;7,8,9,red,up,cycle;1,1;9,9,9,BLUE,WEST,Steady");
        assertEquals(List.of(new FogRecords.Fogger(1, 2, 3, "red", "south", "cycle"),
            new FogRecords.Fogger(9, 9, 9, "blue", "west", "steady")), foggers);
    }

    @Test
    void emptyTextHasNoFoggers() {
        assertTrue(FogRecords.decode(null).isEmpty());
        assertEquals("", FogRecords.encode(List.of()));
    }

    @Test
    void rightClickGoesRoundTheModes() {
        assertEquals("steady", FogRecords.next("cycle"));
        assertEquals("off", FogRecords.next("steady"));
        assertEquals("cycle", FogRecords.next("off"));
        assertEquals("run", FogRecords.clip("steady"));
        assertEquals("still", FogRecords.clip("off"));
    }

    @Test
    void theCycleFogsOnlyInItsBurst() {
        assertFalse(FogRecords.fogging("cycle", 0));
        assertTrue(FogRecords.fogging("cycle", FogRecords.WARM));
        assertFalse(FogRecords.fogging("cycle", FogRecords.BURST_END));
        assertTrue(FogRecords.fogging("cycle", FogRecords.CYCLE + FogRecords.WARM + 1));
        assertTrue(FogRecords.fogging("steady", 7));
        assertFalse(FogRecords.fogging("off", 100));
    }

    @Test
    void theHeaterLoopsSmoothly() {
        assertEquals(FogRecords.heat("cycle", 0), FogRecords.heat("cycle", FogRecords.CYCLE - 1), 0.01);
        assertEquals(1.0, FogRecords.heat("cycle", 100), 1e-9);
        assertEquals(0xFFFFFF, FogRecords.heaterTint(1.0));
        assertEquals(FogRecords.OFF_GLOW, FogRecords.heaterTint(FogRecords.heat("off", 5)));
    }

    @Test
    void facingsAndYaws() {
        assertEquals("south", FogRecords.facingOf(10F));
        assertEquals("west", FogRecords.facingOf(80F));
        assertEquals("north", FogRecords.facingOf(-170F));
        assertEquals("east", FogRecords.facingOf(-95F));
        for (String f : FogRecords.FACINGS) {
            assertEquals(f, FogRecords.facingOf(FogRecords.yaw(f)));
        }
    }

    @Test
    void partyAndNames() {
        assertEquals(FogRecords.COLOURS.get("pink"), FogRecords.fogTint("party", 0));
        assertEquals(FogRecords.COLOURS.get("red"), FogRecords.fogTint("party", FogRecords.PARTY_TICKS));
        assertEquals("Fog Machine (Cyan)", FogRecords.displayName("cyan"));
        assertEquals(10, FogRecords.LIGHTS.size());
    }
}
