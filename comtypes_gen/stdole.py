from enum import IntFlag

from comtypes.gen._00020430_0000_0000_C000_000000000046_0_2_0 import (
    VgaColor, FONTITALIC, Library, Font, Unchecked, OLE_YSIZE_PIXELS, OLE_ENABLEDEFAULTBOOL, FONTSIZE,
    OLE_YPOS_PIXELS, Gray,
    StdPicture, IFont, Picture, FontEvents,
    OLE_HANDLE, OLE_OPTEXCLUSIVE, Checked, IFontDisp,
    StdFont, FONTSTRIKETHROUGH, IFontEventsDisp, OLE_COLOR,
    OLE_XPOS_PIXELS, IPictureDisp,
    OLE_XPOS_HIMETRIC, OLE_XSIZE_CONTAINER, typelib_path, Default,
    OLE_XSIZE_HIMETRIC, OLE_XSIZE_PIXELS,
    FONTUNDERSCORE, IPicture, OLE_XPOS_CONTAINER, Color,
    OLE_YSIZE_HIMETRIC, OLE_YPOS_HIMETRIC, OLE_CANCELBOOL,
    OLE_YSIZE_CONTAINER, Monochrome, OLE_YPOS_CONTAINER,
    FONTNAME, FONTBOLD
)


class LoadPictureConstants(IntFlag):
    Default = 0
    Monochrome = 1
    VgaColor = 2
    Color = 4


class OLE_TRISTATE(IntFlag):
    Unchecked = 0
    Checked = 1
    Gray = 2


__all__ = [
    'OLE_COLOR', 'OLE_XPOS_PIXELS', 'VgaColor', 'FONTITALIC',
    'IPictureDisp', 'Library', 'Font', 'OLE_XPOS_HIMETRIC',
    'OLE_XSIZE_CONTAINER', 'typelib_path', 'Default', 'Unchecked',
    'OLE_YSIZE_PIXELS', 'OLE_XSIZE_HIMETRIC', 'OLE_ENABLEDEFAULTBOOL',
    'FONTSIZE', 'OLE_XSIZE_PIXELS', 'FONTUNDERSCORE', 'IPicture',
    'OLE_YPOS_PIXELS', 'OLE_XPOS_CONTAINER', 'Gray', 'StdPicture',
    'IFont', 'Color', 'OLE_YSIZE_HIMETRIC', 'Picture', 'OLE_HANDLE',
    'FontEvents', 'OLE_YPOS_HIMETRIC', 'OLE_OPTEXCLUSIVE',
    'LoadPictureConstants', 'Checked', 'IFontDisp', 'OLE_CANCELBOOL',
    'OLE_YSIZE_CONTAINER', 'Monochrome', 'OLE_TRISTATE',
    'OLE_YPOS_CONTAINER', 'StdFont', 'FONTSTRIKETHROUGH', 'FONTNAME',
    'IFontEventsDisp', 'FONTBOLD'
]

