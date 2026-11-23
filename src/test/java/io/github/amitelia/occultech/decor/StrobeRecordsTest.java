package io.github.amitelia.occultech.decor;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

class StrobeRecordsTest {

    @Test
    void roundTrips() {
        List<StrobeRecords.Strobe> strobes = List.of(new StrobeRecords.Strobe(10, -60, -3, "red", false, "sweep"),
            new StrobeRecords.Strobe(-30000000, 319, 29999999, "party", true, "off"));
        assertEquals(strobes, StrobeRecords.decode(StrobeRecords.encode(strobes)));
    }

    @Test
    void dropsBrokenEntriesAndKeepsTheRest() {
        List<StrobeRecords.Strobe> strobes = StrobeRecords.decode(
            "1,2,3,red,false,sweep;x,2,3,red,false,sweep;4,5,6,plaid,false,sweep;7,8,9,red,false,jive;1,1;9,9,9,BLUE,true,SCAN");
        assertEquals(List.of(new StrobeRecords.Strobe(1, 2, 3, "red", false, "sweep"),
            new StrobeRecords.Strobe(9, 9, 9, "blue", true, "scan")), strobes);
    }

    @Test
    void oneStrobePerBlock() {
        assertEquals(List.of(new StrobeRecords.Strobe(1, 2, 3, "cyan", true, "drift")),
            StrobeRecords.decode("1,2,3,red,false,sweep;1,2,3,cyan,true,drift"));
    }

    @Test
    void emptyTextHasNoStrobes() {
        assertTrue(StrobeRecords.decode(null).isEmpty());
        assertTrue(StrobeRecords.decode("").isEmpty());
        assertEquals("", StrobeRecords.encode(List.of()));
    }

    @Test
    void rightClickGoesRoundThePrograms() {
        String p = StrobeRecords.FIRST;
        for (int i = 0; i < StrobeRecords.PROGRAMS.size(); i++) {
            p = StrobeRecords.next(p);
        }
        assertEquals(StrobeRecords.FIRST, p);
        assertEquals("off", StrobeRecords.next("strobe"));
        assertEquals("sweep", StrobeRecords.next("off"));
    }

    @Test
    void clipsForEveryProgram() {
        assertEquals("circle", StrobeRecords.clip("circle"));
        assertEquals("still", StrobeRecords.clip("strobe"));
        assertEquals("still", StrobeRecords.clip("off"));
    }

    @Test
    void theFlashStaysUnderThreeASecond() {
        assertTrue(20.0 / StrobeRecords.FLASH_PERIOD < 3.0);
        int lit = 0;
        for (int t = 0; t < StrobeRecords.FLASH_PERIOD; t++) {
            lit += StrobeRecords.beamLit("strobe", t) ? 1 : 0;
        }
        assertEquals(StrobeRecords.FLASH_LIT, lit);
        assertTrue(StrobeRecords.beamLit("sweep", 5));
        assertFalse(StrobeRecords.beamLit("off", 0));
    }

    @Test
    void partyStepsThroughItsColours() {
        assertEquals(StrobeRecords.COLOURS.get("red"), StrobeRecords.tint("party", 0));
        assertEquals(StrobeRecords.COLOURS.get("orange"), StrobeRecords.tint("party", StrobeRecords.PARTY_TICKS));
        assertEquals(StrobeRecords.COLOURS.get("red"),
            StrobeRecords.tint("party", (long) StrobeRecords.PARTY_TICKS * StrobeRecords.PARTY_STEPS.size()));
        assertEquals(0x46E6FF, StrobeRecords.tint("cyan", 99));
    }

    @Test
    void modelsAndNames() {
        assertEquals("occultech_strobe", StrobeRecords.model(false));
        assertEquals("occultech_strobe_ceiling", StrobeRecords.model(true));
        assertEquals("Strobe Light (Violet)", StrobeRecords.displayName("violet"));
        assertEquals("Figure eight", StrobeRecords.programName("figure8"));
        assertTrue(StrobeRecords.isLight("Party"));
        assertFalse(StrobeRecords.isLight("plaid"));
        assertEquals(10, StrobeRecords.LIGHTS.size());
    }
}
