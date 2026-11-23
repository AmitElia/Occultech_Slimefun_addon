package io.github.amitelia.occultech.decor;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

class LampRecordsTest {

    @Test
    void roundTrips() {
        List<LampRecords.Lamp> lamps = List.of(new LampRecords.Lamp(10, -60, -3, "classic", true),
            new LampRecords.Lamp(-30000000, 319, 29999999, "soul", false));
        assertEquals(lamps, LampRecords.decode(LampRecords.encode(lamps)));
    }

    @Test
    void dropsBrokenEntriesAndKeepsTheRest() {
        List<LampRecords.Lamp> lamps = LampRecords.decode("1,2,3,classic,true;x,2,3,ember,true;4,5,6,plaid,true;7,8;9,9,9,FROST,false");
        assertEquals(List.of(new LampRecords.Lamp(1, 2, 3, "classic", true), new LampRecords.Lamp(9, 9, 9, "frost", false)), lamps);
    }

    @Test
    void oneLampPerBlock() {
        assertEquals(List.of(new LampRecords.Lamp(1, 2, 3, "ember", false)),
            LampRecords.decode("1,2,3,classic,true;1,2,3,ember,false"));
    }

    @Test
    void emptyTextHasNoLamps() {
        assertTrue(LampRecords.decode(null).isEmpty());
        assertTrue(LampRecords.decode("").isEmpty());
        assertEquals("", LampRecords.encode(List.of()));
    }

    @Test
    void keysTellNeighboursApart() {
        assertNotEquals(LampRecords.key(0, 0, 0), LampRecords.key(0, 1, 0));
        assertNotEquals(LampRecords.key(-1, 0, 0), LampRecords.key(0, 0, -1));
        assertNotEquals(LampRecords.key(0, -64, 0), LampRecords.key(0, 0, 0));
    }

    @Test
    void modelsAndNames() {
        assertEquals("occultech_lava_lamp_lagoon", LampRecords.model("LAGOON", true));
        assertEquals("occultech_lava_lamp_lagoon_off", LampRecords.model("lagoon", false));
        assertEquals("Lava Lamp (Midnight)", LampRecords.displayName("midnight"));
        assertTrue(LampRecords.isColourway("Orchid"));
        assertFalse(LampRecords.isColourway("plaid"));
        assertEquals(7, LampRecords.COLOURWAYS.size());
    }
}
