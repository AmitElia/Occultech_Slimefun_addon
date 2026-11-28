package io.github.amitelia.occultech.platform;

/** How a menu slot was clicked. */
public record ClickAction(boolean isRightClicked, boolean isShiftClicked) {

    public boolean isRightClicked() {
        return isRightClicked;
    }

    public boolean isShiftClicked() {
        return isShiftClicked;
    }
}
