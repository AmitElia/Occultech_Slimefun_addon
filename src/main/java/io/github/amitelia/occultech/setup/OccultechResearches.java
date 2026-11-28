package io.github.amitelia.occultech.setup;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import io.github.amitelia.occultech.content.ItemCatalog;
import io.github.amitelia.occultech.content.ItemKeys;
import io.github.amitelia.occultech.platform.OcItem;
import io.github.amitelia.occultech.platform.SlimefunBridge.ResearchDef;

/**
 * The researches defined in recipes.yml. Research ids are {@link #BASE_ID} + the file's id and must never change once
 * released, since player unlock data is stored by id.
 */
public final class OccultechResearches {

    private static final int BASE_ID = 262_000;

    private OccultechResearches() {}

    /** Researches over registered items (unknown items are reported in {@code problems}). */
    public static List<ResearchDef> build(ItemCatalog catalog, List<String> problems) {
        List<ResearchDef> out = new ArrayList<>();
        for (ItemCatalog.ResearchDef def : catalog.researches()) {
            List<String> items = new ArrayList<>();
            for (String id : def.items()) {
                String slimefunId = ItemKeys.slimefunId(id);
                if (OcItem.getById(slimefunId) != null) {
                    items.add(slimefunId);
                } else if (catalog.item(id).isEmpty()) {
                    problems.add("Research " + def.key() + " lists unknown item " + id);
                }
            }
            if (!items.isEmpty()) {
                out.add(new ResearchDef("occultech_" + def.key().toLowerCase(Locale.ROOT), BASE_ID + def.id(), def.name(), def.cost(), items));
            }
        }
        return out;
    }
}
