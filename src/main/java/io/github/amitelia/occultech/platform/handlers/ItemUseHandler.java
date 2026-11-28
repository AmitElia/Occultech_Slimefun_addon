package io.github.amitelia.occultech.platform.handlers;

/** Right-click while holding the item (air or block). */
@FunctionalInterface
public interface ItemUseHandler extends ItemHandler {

    void onRightClick(RightClick e);
}
