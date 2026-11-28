package io.github.amitelia.occultech.platform;

import javax.annotation.Nonnull;

import org.bukkit.Material;

/** A guide category (one per tier): key, coloured name, icon and its place in the guide's main page. */
public record OcGroup(@Nonnull String key, @Nonnull String name, @Nonnull Material icon, int slot) {}
