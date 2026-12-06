package io.github.amitelia.occultech.platform;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.UUID;
import java.util.function.Consumer;

import javax.annotation.Nonnull;

import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.Material;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.SkullMeta;

import com.destroystokyo.paper.profile.PlayerProfile;
import com.destroystokyo.paper.profile.ProfileProperty;

/** Builds Occultech item stacks carrying their Slimefun id (replaces Slimefun's {@code SlimefunItemStack}). */
public final class OcItemStack {

    private OcItemStack() {}

    /** A stack of {@code material} named {@code name} (with {@code &} colours), {@code look} styling its meta. */
    @Nonnull
    public static ItemStack create(@Nonnull String id, @Nonnull Material material, @Nonnull String name, @Nonnull Consumer<ItemMeta> look) {
        ItemStack stack = new ItemStack(material);
        ItemMeta meta = stack.getItemMeta();
        meta.setDisplayName(color(name));
        look.accept(meta);
        ItemIds.set(meta, id);
        if (material.isBlock()) {
            ItemIds.setBlock(meta, id);   // what SlimeFunCore needs to store the block when it is placed
        }
        meta.getPersistentDataContainer().set(ItemLooks.MARK, org.bukkit.persistence.PersistentDataType.BYTE, (byte) 1);
        stack.setItemMeta(meta);
        return stack;
    }

    @Nonnull
    public static ItemStack create(@Nonnull String id, @Nonnull Material material, @Nonnull String name, @Nonnull String... lore) {
        List<String> lines = new ArrayList<>();
        for (String line : lore) {
            lines.add(color(line));
        }
        return create(id, material, name, meta -> meta.setLore(lines));
    }

    /** A player head with a Minecraft texture hash (the part after {@code textures.minecraft.net/texture/}). */
    @Nonnull
    public static ItemStack head(@Nonnull String id, @Nonnull String textureHash, @Nonnull String name, @Nonnull Consumer<ItemMeta> look) {
        return create(id, Material.PLAYER_HEAD, name, meta -> {
            if (meta instanceof SkullMeta skull) {
                PlayerProfile profile = Bukkit.createProfile(UUID.nameUUIDFromBytes(textureHash.getBytes(StandardCharsets.UTF_8)), "occultech");
                String json = "{\"textures\":{\"SKIN\":{\"url\":\"http://textures.minecraft.net/texture/" + textureHash + "\"}}}";
                profile.setProperty(new ProfileProperty("textures", Base64.getEncoder().encodeToString(json.getBytes(StandardCharsets.UTF_8))));
                skull.setPlayerProfile(profile);
            }
            look.accept(meta);
        });
    }

    private static String color(String text) {
        return ChatColor.translateAlternateColorCodes('&', text);
    }
}
