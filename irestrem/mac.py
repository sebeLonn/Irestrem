"""Small macOS integrations. Each one is skipped when PyObjC is unavailable."""

from __future__ import annotations

import ctypes
import logging

log = logging.getLogger(__name__)

try:
    import objc
    from AppKit import (NSImage, NSMenu, NSMenuItem, NSScreenSaverWindowLevel, NSSound,
                        NSStatusBar, NSVariableStatusItemLength,
                        NSWindowCollectionBehaviorCanJoinAllSpaces,
                        NSWindowCollectionBehaviorFullScreenAuxiliary)
    from Foundation import NSObject
    AVAILABLE = True
except ImportError:
    AVAILABLE = False


def play_sound(name: str) -> None:
    if AVAILABLE:
        sound = NSSound.soundNamed_(name)
        if sound:
            sound.play()


def raise_above_everything(widget) -> None:
    """Put a window over the menu bar and over full-screen apps."""
    if not AVAILABLE:
        return
    try:
        view = objc.objc_object(c_void_p=ctypes.c_void_p(int(widget.winId())))
        window = view.window()
        window.setLevel_(NSScreenSaverWindowLevel)
        window.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces
                                      | NSWindowCollectionBehaviorFullScreenAuxiliary)
    except Exception:
        log.exception('Could not raise the break window')


if AVAILABLE:
    class _MenuTarget(NSObject):
        def run_(self, item):
            self.actions[item.tag()]()


class MenuBar:
    """Countdown and actions in the macOS menu bar."""

    def __init__(self, actions) -> None:
        """actions: list of (key, callable); None adds a separator."""
        self._title = None
        self._item = None
        self._entries = {}
        if not AVAILABLE:
            return
        self._target = _MenuTarget.alloc().init()
        self._target.actions = [a[1] if a else None for a in actions]
        self._item = NSStatusBar.systemStatusBar().statusItemWithLength_(
            NSVariableStatusItemLength)
        image = NSImage.imageWithSystemSymbolName_accessibilityDescription_('eye', 'Irestrem')
        if image:
            image.setTemplate_(True)
            self._item.button().setImage_(image)
            self._item.button().setImagePosition_(2)   # image left of the title
        menu = NSMenu.alloc().init()
        for tag, action in enumerate(actions):
            if action is None:
                menu.addItem_(NSMenuItem.separatorItem())
                continue
            entry = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_('', 'run:', '')
            entry.setTarget_(self._target)
            entry.setTag_(tag)
            menu.addItem_(entry)
            self._entries[action[0]] = entry
        self._item.setMenu_(menu)

    @property
    def available(self) -> bool:
        return self._item is not None

    def set_title(self, title: str) -> None:
        if self._item and title != self._title:
            self._title = title
            self._item.button().setTitle_(f' {title}')

    def set_text(self, key: str, text: str) -> None:
        if key in self._entries and self._entries[key].title() != text:
            self._entries[key].setTitle_(text)

    def remove(self) -> None:
        if self._item:
            NSStatusBar.systemStatusBar().removeStatusItem_(self._item)
            self._item = None
