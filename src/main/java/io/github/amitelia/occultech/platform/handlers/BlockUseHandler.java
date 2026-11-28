package io.github.amitelia.occultech.platform.handlers;

/** Right-click on a placed Occultech block of this item. */
@FunctionalInterface
public interface BlockUseHandler extends ItemHandler {

    void onRightClick(RightClick e);
}
