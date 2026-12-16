from enum import IntFlag

from comtypes.gen._944DE083_8FB8_45CF_BCB7_C477ACB2F897_0_1_0 import (
    UIA_IsRequiredForFormPropertyId,
    UIA_RangeValueIsReadOnlyPropertyId,
    UIA_SayAsInterpretAsAttributeId, UIA_TransformCanMovePropertyId,
    UIA_HostedFragmentRootsInvalidatedEventId,
    UIA_HorizontalTextAlignmentAttributeId,
    UIA_MarginLeadingAttributeId, IUIAutomationWindowPattern,
    UIA_RangeValueMinimumPropertyId, UIA_DocumentControlTypeId,
    UIA_OutlineColorPropertyId, UIA_LayoutInvalidatedEventId,
    UIA_ToolBarControlTypeId, UIA_AnnotationTargetPropertyId,
    UIA_DragDropEffectPropertyId, NavigateDirection_Parent,
    UIA_IsScrollItemPatternAvailablePropertyId,
    IUIAutomationElementArray,
    TextEditChangeType_CompositionFinalized, UIA_WindowPatternId,
    AnnotationType_GrammarError, UIA_SelectionPatternId,
    UIA_PaneControlTypeId, IUIAutomationDropTargetPattern,
    CoalesceEventsOptions_Disabled, IUIAutomationTextChildPattern,
    TextUnit_Character,
    UIA_IsVirtualizedItemPatternAvailablePropertyId,
    UIA_SelectionPattern2Id, UIA_InvokePatternId,
    UIA_StyleIdAttributeId, UIA_IsWindowPatternAvailablePropertyId,
    UIA_IsTextPatternAvailablePropertyId, UIA_FrameworkIdPropertyId,
    UIA_TableItemColumnHeaderItemsPropertyId,
    IUIAutomationDragPattern, ScrollAmount_SmallIncrement,
    UIA_TransformPattern2Id, AnnotationType_CircularReferenceError,
    UIA_ListItemControlTypeId,
    UIA_IsRangeValuePatternAvailablePropertyId,
    IUIAutomationAndCondition, AnnotationType_EditingLockedChange,
    IUIAutomationPropertyCondition, IUIAutomationTreeWalker,
    UIA_SummaryChangeId, UIA_ScrollPatternId, DockPosition_Right,
    IUIAutomation, UIA_SplitButtonControlTypeId,
    UIA_IsStylesPatternAvailablePropertyId, UIA_HelpTextPropertyId,
    UIA_Transform2ZoomLevelPropertyId, UIA_RangeValueValuePropertyId,
    UIA_StylesShapePropertyId, IAccessible,
    IUIAutomationTransformPattern,
    UIA_OptimizeForVisualContentPropertyId, IRawElementProviderSimple,
    HeadingLevel2, ScrollAmount_LargeIncrement,
    UIA_SelectionIsSelectionRequiredPropertyId,
    WindowVisualState_Normal, UIA_ToggleToggleStatePropertyId,
    UIA_GridRowCountPropertyId, UIA_ScrollVerticalViewSizePropertyId,
    UIA_StylesStyleIdPropertyId,
    UIA_IsObjectModelPatternAvailablePropertyId,
    UIA_EditControlTypeId, ProviderOptions_NonClientAreaProvider,
    UIA_SelectionCanSelectMultiplePropertyId,
    IUIAutomationTableItemPattern, UIA_FullDescriptionPropertyId,
    ConnectionRecoveryBehaviorOptions_Enabled,
    UIA_TextFlowDirectionsAttributeId,
    UIA_DropTarget_DragLeaveEventId, IUIAutomationMultipleViewPattern,
    UIA_IsInvokePatternAvailablePropertyId,
    TreeTraversalOptions_PostOrder, UIA_FontSizeAttributeId,
    IUIAutomationValuePattern, UIA_IndentationLeadingAttributeId,
    IUIAutomationBoolCondition, IUIAutomation5,
    UIA_DragGrabbedItemsPropertyId, UIA_FillColorPropertyId,
    UIA_IsPasswordPropertyId, UIA_LegacyIAccessibleValuePropertyId,
    UIA_IsTextChildPatternAvailablePropertyId,
    AnnotationType_TrackChanges, AnnotationType_InsertionChange,
    NotificationKind_ItemRemoved,
    UIA_IsDropTargetPatternAvailablePropertyId,
    UIA_ToolTipControlTypeId, StyleId_Quote,
    UIA_Invoke_InvokedEventId, UIA_LabeledByPropertyId,
    AutomationElementMode_Full, OrientationType_Vertical,
    UIA_IsActiveAttributeId, ScrollAmount_NoAmount,
    NotificationProcessing_ImportantCurrentThenMostRecent,
    UIA_VisualEffectsPropertyId,
    SynchronizedInputType_RightMouseDown,
    AnnotationType_AdvancedProofingIssue,
    UIA_IsTableItemPatternAvailablePropertyId,
    IUIAutomationTextRangeArray, StyleId_Custom, StyleId_Emphasis,
    UIA_ClassNamePropertyId,
    UIA_IsTransformPatternAvailablePropertyId,
    UIA_IsItemContainerPatternAvailablePropertyId,
    UIA_OutlineThicknessPropertyId,
    SynchronizedInputType_LeftMouseDown, IUIAutomationGridItemPattern,
    PropertyConditionFlags_IgnoreCase,
    IUIAutomationProxyFactoryMapping, UIA_TreeItemControlTypeId,
    WindowInteractionState_NotResponding,
    UIA_IsDockPatternAvailablePropertyId,
    UIA_ScrollVerticalScrollPercentPropertyId,
    UIA_FontNameAttributeId, UIA_IsTextPattern2AvailablePropertyId, UIA_TableItemPatternId,
    UIA_StylesFillPatternColorPropertyId,
    StructureChangeType_ChildrenReordered, UIA_StylesPatternId,
    UIA_SpreadsheetItemPatternId, UIA_ButtonControlTypeId,
    NavigateDirection_PreviousSibling, UIA_ValueValuePropertyId,
    IUIAutomationSynchronizedInputPattern, UIA_IsHiddenAttributeId,
    AnnotationType_Footer, UIA_RangeValueSmallChangePropertyId,
    UIA_LinkAttributeId, IUIAutomationElement5,
    ProviderOptions_ServerSideProvider, TextUnit_Page,
    SupportedTextSelection_None, UIA_OverlineColorAttributeId,
    UIA_AfterParagraphSpacingAttributeId,
    UIA_AriaPropertiesPropertyId, TextUnit_Line,
    UIA_IsSubscriptAttributeId, UIA_MultipleViewCurrentViewPropertyId,
    UIA_TextEdit_ConversionTargetChangedEventId,
    UIA_ItemStatusPropertyId, UIA_LevelPropertyId,
    UIA_FlowsFromPropertyId, UIA_CapStyleAttributeId,
    UIA_DropTargetDropTargetEffectPropertyId, UIA_DragPatternId,
    UIA_MainLandmarkTypeId, IUIAutomationProxyFactory,
    UIA_IsTablePatternAvailablePropertyId,
    TextEditChangeType_AutoComplete,
    UIA_BeforeParagraphSpacingAttributeId, IUIAutomationElement2,
    IUIAutomationCondition, HeadingLevel5, UIA_DockPatternId,
    UIA_TransformCanRotatePropertyId, IUIAutomationTextPattern2,
    UIA_IsTogglePatternAvailablePropertyId,
    AnnotationType_DataValidationError,
    UIA_BoundingRectanglePropertyId, DockPosition_Fill,
    UIA_IsOffscreenPropertyId, UIA_TableRowOrColumnMajorPropertyId,
    UIA_VirtualizedItemPatternId, HeadingLevel3,
    AnnotationType_Highlighted, NotificationKind_ItemAdded,
    UIA_ControllerForPropertyId, StyleId_Heading2,
    UIA_HeaderControlTypeId, AnnotationType_Sensitive,
    UIA_ToolTipOpenedEventId,
    UIA_IsExpandCollapsePatternAvailablePropertyId,
    WindowVisualState_Maximized, RowOrColumnMajor_Indeterminate,
    UIA_IsSpreadsheetItemPatternAvailablePropertyId,
    UIA_MultipleViewPatternId, UIA_IsLegacyIAccessiblePatternAvailablePropertyId, Polite,
    AnnotationType_Comment, UIA_OverlineStyleAttributeId,
    UIA_SearchLandmarkTypeId, TextEditChangeType_None,
    IUIAutomationTextPattern, WindowVisualState_Minimized,
    UIA_IsDataValidForFormPropertyId,
    UIA_Text_TextSelectionChangedEventId, UIA_BulletStyleAttributeId,
    UIA_InputReachedTargetEventId, ProviderOptions_UseComThreading,
    IUIAutomationStructureChangedEventHandler, StyleId_Title,
    IUIAutomationSpreadsheetItemPattern, TextUnit_Format,
    UIA_NamePropertyId, UIA_Selection2ItemCountPropertyId,
    UIA_ScrollHorizontalScrollPercentPropertyId,
    IUIAutomationLegacyIAccessiblePattern, UIA_CalendarControlTypeId,
    UIA_AnnotationObjectsPropertyId,
    IUIAutomationPropertyChangedEventHandler,
    UIA_SynchronizedInputPatternId, OrientationType_None,
    UIA_IsAnnotationPatternAvailablePropertyId,
    UIA_WindowWindowVisualStatePropertyId, UIA_DataGridControlTypeId,
    UIA_AriaRolePropertyId, UIA_AutomationFocusChangedEventId,
    UIA_IsReadOnlyAttributeId, TreeScope_Descendants,
    IUIAutomationTextRange, UIA_ValueIsReadOnlyPropertyId,
    ProviderOptions_ClientSideProvider,
    UIA_SpreadsheetItemFormulaPropertyId, TreeScope_Subtree,
    UIA_DescribedByPropertyId, IUIAutomationScrollPattern,
    UIA_RangeValueMaximumPropertyId, UIA_FlowsToPropertyId,
    UIA_TextPattern2Id,
    UIA_SelectionItem_ElementAddedToSelectionEventId,
    UIA_DropTarget_DroppedEventId, SynchronizedInputType_RightMouseUp,
    IUIAutomationNotCondition, UIA_LegacyIAccessibleHelpPropertyId,
    UIA_ItemTypePropertyId, AnnotationType_Unknown,
    UIA_WindowIsModalPropertyId, UIA_TogglePatternId,
    StyleId_Heading5, IUIAutomationElement, IUIAutomationElement3,
    TreeTraversalOptions_LastToFirstOrder, TreeScope_None,
    UIA_MenuOpenedEventId, UIA_WindowWindowInteractionStatePropertyId,
    AnnotationType_DeletionChange, UIA_GridPatternId,
    UIA_IsDialogPropertyId,
    UIA_SelectionItem_ElementRemovedFromSelectionEventId,
    UIA_CenterPointPropertyId, UIA_ImageControlTypeId,
    NotificationProcessing_CurrentThenMostRecent, StyleId_Heading8,
    IUIAutomationTextEditTextChangedEventHandler, StyleId_Heading7,
    ToggleState_On, UIA_Transform2CanZoomPropertyId,
    WindowInteractionState_BlockedByModalWindow,
    UIA_StylesStyleNamePropertyId, UIA_SpreadsheetPatternId,
    IUIAutomationElement9, TreeScope_Element,
    UIA_ForegroundColorAttributeId, UIA_IsContentElementPropertyId,
    UIA_ScrollBarControlTypeId, ExtendedProperty,
    UIA_AnnotationDateTimePropertyId, UIA_AccessKeyPropertyId,
    UIA_TransformCanResizePropertyId,
    UIA_Selection_InvalidatedEventId, UIA_ObjectModelPatternId,
    SynchronizedInputType_KeyDown,
    ExpandCollapseState_PartiallyExpanded,
    UIA_Text_TextChangedEventId, AutomationElementMode_None,
    UIA_OutlineStylesAttributeId,
    ProviderOptions_UseClientCoordinates,
    UIA_UnderlineColorAttributeId, UIA_TablePatternId,
    UIA_SpreadsheetItemAnnotationTypesPropertyId,
    UIA_IsMultipleViewPatternAvailablePropertyId,
    UIA_AutomationPropertyChangedEventId,
    UIA_NavigationLandmarkTypeId,
    UIA_IsDragPatternAvailablePropertyId,
    CoalesceEventsOptions_Enabled, IUIAutomationElement8,
    HeadingLevel9, ScrollAmount_SmallDecrement,
    UIA_AsyncContentLoadedEventId, UIA_BackgroundColorAttributeId,
    DockPosition_None, UIA_ProcessIdPropertyId,
    ZoomUnit_LargeDecrement,
    UIA_SpreadsheetItemAnnotationObjectsPropertyId,
    AnnotationType_Footnote, UIA_IsValuePatternAvailablePropertyId,
    UIA_SizeOfSetPropertyId,
    UIA_IsSelectionPatternAvailablePropertyId,
    UIA_ActiveTextPositionChangedEventId,
    ExpandCollapseState_Collapsed, UIA_StatusBarControlTypeId,
    IUIAutomationDockPattern, UIA_DragIsGrabbedPropertyId,
    IUIAutomationTextRange2, UIA_NotificationEventId, HeadingLevel7,
    UIA_TransformPatternId,
    UIA_LegacyIAccessibleKeyboardShortcutPropertyId,
    RowOrColumnMajor_RowMajor, UIA_ClickablePointPropertyId,
    UIA_IsItalicAttributeId, UIA_LegacyIAccessibleNamePropertyId, Off,
    IUIAutomation6, UIA_LandmarkTypePropertyId,
    UIA_DataItemControlTypeId, UIA_CulturePropertyId,
    UIA_Selection2FirstSelectedItemPropertyId,
    IUIAutomationCacheRequest, AnnotationType_SpellingError,
    UIA_SelectionItemPatternId, UIA_TitleBarControlTypeId,
    HeadingLevel4, IUIAutomationElement6,
    UIA_ScrollVerticallyScrollablePropertyId,
    IUIAutomationVirtualizedItemPattern,
    UIA_NativeWindowHandlePropertyId, AnnotationType_FormatChange,
    UIA_RangeValueLargeChangePropertyId,
    UIA_SayAsInterpretAsMetadataId,
    UIA_Selection2LastSelectedItemPropertyId,
    UIA_StylesFillPatternStylePropertyId,
    AnnotationType_ExternalChange, UIA_AnnotationAuthorPropertyId,
    NotificationProcessing_ImportantAll, UIA_PositionInSetPropertyId,
    ExpandCollapseState_LeafNode, IUIAutomationSpreadsheetPattern,
    UIA_InputReachedOtherElementEventId,
    UIA_MarginTrailingAttributeId, ProviderOptions_OverrideProvider,
    UIA_StrikethroughColorAttributeId,
    UIA_TableColumnHeadersPropertyId,
    UIA_GridItemColumnSpanPropertyId, UIA_RuntimeIdPropertyId,
    UIA_HasKeyboardFocusPropertyId, UIA_TextControlTypeId,
    UIA_RadioButtonControlTypeId, UIA_CaretBidiModeAttributeId,
    UIA_ControlTypePropertyId, UIA_LiveRegionChangedEventId,
    UIA_LegacyIAccessibleStatePropertyId, UIA_ValuePatternId,
    UIA_AnnotationPatternId,
    UIA_AnnotationAnnotationTypeNamePropertyId, HeadingLevel6,
    UIA_TextEdit_TextChangedEventId, TreeScope_Children,
    IUIAutomation3, UIA_IsGridPatternAvailablePropertyId,
    SupportedTextSelection_Single, UIA_ProviderDescriptionPropertyId,
    UIA_StylesExtendedPropertiesPropertyId,
    TextEditChangeType_AutoCorrect, AnnotationType_FormulaError,
    StyleId_Heading4, WindowInteractionState_Closing,
    TextEditChangeType_Composition, NavigateDirection_LastChild,
    UIA_IsSpreadsheetPatternAvailablePropertyId, Library,
    TextPatternRangeEndpoint_End, StyleId_Heading9,
    NotificationKind_ActionCompleted, UIA_IsEnabledPropertyId,
    OrientationType_Horizontal, UIA_GridItemRowPropertyId, SynchronizedInputType_LeftMouseUp, UIA_CustomLandmarkTypeId,
    UIA_MarginTopAttributeId, UIA_ToolTipClosedEventId,
    UIA_IsControlElementPropertyId, IUIAutomationTablePattern,
    UIA_AnnotationTypesAttributeId, UIA_LiveSettingPropertyId,
    UIA_MenuBarControlTypeId, StyleId_BulletedList,
    UIA_IsCustomNavigationPatternAvailablePropertyId,
    UIA_IndentationFirstLineAttributeId,
    UIA_DropTargetDropTargetEffectsPropertyId,
    UIA_AppBarControlTypeId, UIA_AcceleratorKeyPropertyId,
    UIA_Selection2CurrentSelectedItemPropertyId,
    UIA_UnderlineStyleAttributeId,
    WindowInteractionState_ReadyForUserInteraction,
    UIA_ExpandCollapsePatternId, DockPosition_Bottom,
    UIA_FillTypePropertyId, IUIAutomationTogglePattern,
    NavigateDirection_NextSibling, StyleId_Heading6,
    UIA_ExpandCollapseExpandCollapseStatePropertyId,
    UIA_StyleNameAttributeId, UIA_WindowCanMinimizePropertyId,
    AnnotationType_Header, UIA_IsTextEditPatternAvailablePropertyId,
    TextUnit_Word, UIA_Drag_DragCancelEventId, AnnotationType_Endnote,
    UIA_LegacyIAccessibleDefaultActionPropertyId,
    UIA_MultipleViewSupportedViewsPropertyId, TreeScope_Ancestors,
    UIA_SemanticZoomControlTypeId, UIA_DropTarget_DragEnterEventId,
    StyleId_Normal, UiaChangeInfo, IUIAutomationRangeValuePattern,
    UIA_StylesFillColorPropertyId, AnnotationType_ConflictingChange,
    HeadingLevel1, UIA_MenuModeEndEventId,
    StructureChangeType_ChildrenBulkRemoved,
    PropertyConditionFlags_MatchSubstring,
    IUIAutomationAnnotationPattern, UIA_MenuModeStartEventId,
    HeadingLevel8, ProviderOptions_ProviderOwnsSetFocus,
    WindowInteractionState_Running, NotificationKind_Other,
    UIA_AnnotationAnnotationTypeIdPropertyId, UIA_RangeValuePatternId,
    IUIAutomationTextEditPattern, UIA_SpinnerControlTypeId,
    UIA_MenuItemControlTypeId, ZoomUnit_LargeIncrement,
    UIA_InputDiscardedEventId, TextPatternRangeEndpoint_Start, ToggleState_Off,
    UIA_LocalizedLandmarkTypePropertyId,
    IUIAutomationItemContainerPattern,
    UIA_LegacyIAccessibleChildIdPropertyId, TextUnit_Paragraph,
    UIA_LineSpacingAttributeId, StyleId_Subtitle,
    UIA_AnnotationTypesPropertyId, StructureChangeType_ChildAdded,
    UIA_SizePropertyId, UIA_ScrollItemPatternId,
    NotificationProcessing_All, UIA_Drag_DragCompleteEventId,
    UIA_IsKeyboardFocusablePropertyId, UIA_TabControlTypeId,
    IUIAutomationElement4, RowOrColumnMajor_ColumnMajor,
    UIA_TreeControlTypeId, TextUnit_Document, UIA_ChangesEventId,
    UIA_LegacyIAccessiblePatternId,
    UIA_LegacyIAccessibleDescriptionPropertyId,
    UIA_GridItemColumnPropertyId, UIA_TextChildPatternId,
    UIA_SelectionActiveEndAttributeId, ZoomUnit_NoAmount, StyleId_Heading3, AnnotationType_Author, IUIAutomationGridPattern,
    UIA_TableControlTypeId, UIA_MarginBottomAttributeId,
    NavigateDirection_FirstChild, IUIAutomationEventHandler,
    StructureChangeType_ChildrenInvalidated,
    UIA_WindowCanMaximizePropertyId, UIA_AutomationIdPropertyId,
    UIA_DockDockPositionPropertyId, IUIAutomationStylesPattern,
    typelib_path, UIA_CustomControlTypeId,
    AnnotationType_UnsyncedChange, NotificationKind_ActionAborted,
    ScrollAmount_LargeDecrement, UIA_HeaderItemControlTypeId,
    UIA_ListControlTypeId, SupportedTextSelection_Multiple,
    UIA_LocalizedControlTypePropertyId, AnnotationType_MoveChange,
    UIA_TableRowHeadersPropertyId,
    UIA_IsSelectionItemPatternAvailablePropertyId,
    IUIAutomationChangesEventHandler, UIA_TabsAttributeId,
    UIA_ScrollHorizontallyScrollablePropertyId,
    IUIAutomationTextRange3,
    ConnectionRecoveryBehaviorOptions_Disabled,
    UIA_TabItemControlTypeId, UIA_FormLandmarkTypeId,
    UIA_FontWeightAttributeId, ProviderOptions_HasNativeIAccessible,
    UIA_AnnotationObjectsAttributeId, UIA_StructureChangedEventId,
    UIA_SelectionItem_ElementSelectedEventId,
    ProviderOptions_RefuseNonClientSupport, UIA_SystemAlertEventId,
    TreeTraversalOptions_Default,
    UIA_GridItemContainingGridPropertyId, IUIAutomation2,
    StyleId_NumberedList, DockPosition_Top,
    StructureChangeType_ChildrenBulkAdded,
    IUIAutomationSelectionPattern,
    UIA_TableItemRowHeaderItemsPropertyId,
    UIA_WindowIsTopmostPropertyId, UIA_SeparatorControlTypeId,
    UIA_Transform2ZoomMaximumPropertyId,
    IUIAutomationSelectionPattern2, UIA_IsPeripheralPropertyId,
    IUIAutomationActiveTextPositionChangedEventHandler,
    HeadingLevel_None, UIA_ProgressBarControlTypeId,
    IUIAutomationProxyFactoryEntry, UIA_GridItemRowSpanPropertyId,
    ExpandCollapseState_Expanded, PropertyConditionFlags_None,
    Assertive, UIA_GroupControlTypeId, DockPosition_Left,
    UIA_RotationPropertyId, IUIAutomationNotificationEventHandler,
    UIA_IsSynchronizedInputPatternAvailablePropertyId,
    UIA_GridItemPatternId, IUIAutomationCustomNavigationPattern,
    UIA_ThumbControlTypeId, IUIAutomationTransformPattern2,
    UIA_Window_WindowOpenedEventId, IUIAutomationOrCondition,
    UIA_MenuClosedEventId, IUIAutomation4,
    UIA_IsSuperscriptAttributeId,
    IUIAutomationFocusChangedEventHandler,
    NotificationProcessing_MostRecent,
    UIA_LegacyIAccessibleRolePropertyId,
    UIA_IsScrollPatternAvailablePropertyId,
    SynchronizedInputType_KeyUp, IUIAutomationExpandCollapsePattern,
    UIA_WindowControlTypeId, UIA_SliderControlTypeId,
    UIA_GridColumnCountPropertyId, UIA_TextPatternId,
    IUIAutomationEventHandlerGroup, UIA_StrikethroughStyleAttributeId,
    UIA_LegacyIAccessibleSelectionPropertyId,
    UIA_SelectionItemSelectionContainerPropertyId, TreeScope_Parent,
    UIA_Drag_DragStartEventId, UIA_IsTransformPattern2AvailablePropertyId,
    ToggleState_Indeterminate, UIA_HeadingLevelPropertyId,
    UIA_IndentationTrailingAttributeId, UIA_ComboBoxControlTypeId,
    UIA_HyperlinkControlTypeId,
    NotificationProcessing_ImportantMostRecent,
    ZoomUnit_SmallDecrement, UIA_ScrollHorizontalViewSizePropertyId,
    UIA_DragDropEffectsPropertyId,
    UIA_Transform2ZoomMinimumPropertyId,
    UIA_AnimationStyleAttributeId,
    UIA_IsSelectionPattern2AvailablePropertyId, StyleId_Heading1,
    AnnotationType_Mathematics, UIA_ItemContainerPatternId,
    UIA_Window_WindowClosedEventId,
    UIA_IsGridItemPatternAvailablePropertyId, CUIAutomation,
    IUIAutomationScrollItemPattern, IUIAutomationElement7,
    UIA_TextEditPatternId, CUIAutomation8,
    UIA_SelectionItemIsSelectedPropertyId, UIA_MenuControlTypeId, UIA_CaretPositionAttributeId,
    IUIAutomationObjectModelPattern, IUIAutomationInvokePattern,
    IUIAutomationSelectionItemPattern, UIA_OrientationPropertyId,
    UIA_DropTargetPatternId, UIA_SelectionSelectionPropertyId,
    ZoomUnit_SmallIncrement, UIA_CustomNavigationPatternId,
    UIA_CultureAttributeId, UIA_CheckBoxControlTypeId,
    StructureChangeType_ChildRemoved
)


class OrientationType(IntFlag):
    OrientationType_None = 0
    OrientationType_Horizontal = 1
    OrientationType_Vertical = 2


class ToggleState(IntFlag):
    ToggleState_Off = 0
    ToggleState_On = 1
    ToggleState_Indeterminate = 2


class WindowVisualState(IntFlag):
    WindowVisualState_Normal = 0
    WindowVisualState_Maximized = 1
    WindowVisualState_Minimized = 2


class WindowInteractionState(IntFlag):
    WindowInteractionState_Running = 0
    WindowInteractionState_Closing = 1
    WindowInteractionState_ReadyForUserInteraction = 2
    WindowInteractionState_BlockedByModalWindow = 3
    WindowInteractionState_NotResponding = 4


class StructureChangeType(IntFlag):
    StructureChangeType_ChildAdded = 0
    StructureChangeType_ChildRemoved = 1
    StructureChangeType_ChildrenInvalidated = 2
    StructureChangeType_ChildrenBulkAdded = 3
    StructureChangeType_ChildrenBulkRemoved = 4
    StructureChangeType_ChildrenReordered = 5


class TreeScope(IntFlag):
    TreeScope_None = 0
    TreeScope_Element = 1
    TreeScope_Children = 2
    TreeScope_Descendants = 4
    TreeScope_Parent = 8
    TreeScope_Ancestors = 16
    TreeScope_Subtree = 7


class TextEditChangeType(IntFlag):
    TextEditChangeType_None = 0
    TextEditChangeType_AutoCorrect = 1
    TextEditChangeType_Composition = 2
    TextEditChangeType_CompositionFinalized = 3
    TextEditChangeType_AutoComplete = 4


class ExpandCollapseState(IntFlag):
    ExpandCollapseState_Collapsed = 0
    ExpandCollapseState_Expanded = 1
    ExpandCollapseState_PartiallyExpanded = 2
    ExpandCollapseState_LeafNode = 3


class NotificationKind(IntFlag):
    NotificationKind_ItemAdded = 0
    NotificationKind_ItemRemoved = 1
    NotificationKind_ActionCompleted = 2
    NotificationKind_ActionAborted = 3
    NotificationKind_Other = 4


class NotificationProcessing(IntFlag):
    NotificationProcessing_ImportantAll = 0
    NotificationProcessing_ImportantMostRecent = 1
    NotificationProcessing_All = 2
    NotificationProcessing_MostRecent = 3
    NotificationProcessing_CurrentThenMostRecent = 4
    NotificationProcessing_ImportantCurrentThenMostRecent = 5


class TextPatternRangeEndpoint(IntFlag):
    TextPatternRangeEndpoint_Start = 0
    TextPatternRangeEndpoint_End = 1


class TextUnit(IntFlag):
    TextUnit_Character = 0
    TextUnit_Format = 1
    TextUnit_Word = 2
    TextUnit_Line = 3
    TextUnit_Paragraph = 4
    TextUnit_Page = 5
    TextUnit_Document = 6


class ZoomUnit(IntFlag):
    ZoomUnit_NoAmount = 0
    ZoomUnit_LargeDecrement = 1
    ZoomUnit_SmallDecrement = 2
    ZoomUnit_LargeIncrement = 3
    ZoomUnit_SmallIncrement = 4


class AutomationElementMode(IntFlag):
    AutomationElementMode_None = 0
    AutomationElementMode_Full = 1


class DockPosition(IntFlag):
    DockPosition_Top = 0
    DockPosition_Left = 1
    DockPosition_Bottom = 2
    DockPosition_Right = 3
    DockPosition_Fill = 4
    DockPosition_None = 5


class PropertyConditionFlags(IntFlag):
    PropertyConditionFlags_None = 0
    PropertyConditionFlags_IgnoreCase = 1
    PropertyConditionFlags_MatchSubstring = 2


class LiveSetting(IntFlag):
    Off = 0
    Polite = 1
    Assertive = 2


class SupportedTextSelection(IntFlag):
    SupportedTextSelection_None = 0
    SupportedTextSelection_Single = 1
    SupportedTextSelection_Multiple = 2


class ScrollAmount(IntFlag):
    ScrollAmount_LargeDecrement = 0
    ScrollAmount_SmallDecrement = 1
    ScrollAmount_NoAmount = 2
    ScrollAmount_LargeIncrement = 3
    ScrollAmount_SmallIncrement = 4


class TreeTraversalOptions(IntFlag):
    TreeTraversalOptions_Default = 0
    TreeTraversalOptions_PostOrder = 1
    TreeTraversalOptions_LastToFirstOrder = 2


class NavigateDirection(IntFlag):
    NavigateDirection_Parent = 0
    NavigateDirection_NextSibling = 1
    NavigateDirection_PreviousSibling = 2
    NavigateDirection_FirstChild = 3
    NavigateDirection_LastChild = 4


class ConnectionRecoveryBehaviorOptions(IntFlag):
    ConnectionRecoveryBehaviorOptions_Disabled = 0
    ConnectionRecoveryBehaviorOptions_Enabled = 1


class CoalesceEventsOptions(IntFlag):
    CoalesceEventsOptions_Disabled = 0
    CoalesceEventsOptions_Enabled = 1


class ProviderOptions(IntFlag):
    ProviderOptions_ClientSideProvider = 1
    ProviderOptions_ServerSideProvider = 2
    ProviderOptions_NonClientAreaProvider = 4
    ProviderOptions_OverrideProvider = 8
    ProviderOptions_ProviderOwnsSetFocus = 16
    ProviderOptions_UseComThreading = 32
    ProviderOptions_RefuseNonClientSupport = 64
    ProviderOptions_HasNativeIAccessible = 128
    ProviderOptions_UseClientCoordinates = 256


class SynchronizedInputType(IntFlag):
    SynchronizedInputType_KeyUp = 1
    SynchronizedInputType_KeyDown = 2
    SynchronizedInputType_LeftMouseUp = 4
    SynchronizedInputType_LeftMouseDown = 8
    SynchronizedInputType_RightMouseUp = 16
    SynchronizedInputType_RightMouseDown = 32


class RowOrColumnMajor(IntFlag):
    RowOrColumnMajor_RowMajor = 0
    RowOrColumnMajor_ColumnMajor = 1
    RowOrColumnMajor_Indeterminate = 2


__all__ = [
    'UIA_IsRequiredForFormPropertyId',
    'UIA_RangeValueIsReadOnlyPropertyId',
    'UIA_SayAsInterpretAsAttributeId',
    'UIA_TransformCanMovePropertyId',
    'UIA_HostedFragmentRootsInvalidatedEventId',
    'UIA_HorizontalTextAlignmentAttributeId',
    'UIA_MarginLeadingAttributeId', 'SupportedTextSelection',
    'IUIAutomationWindowPattern', 'UIA_RangeValueMinimumPropertyId',
    'UIA_DocumentControlTypeId', 'UIA_OutlineColorPropertyId',
    'UIA_LayoutInvalidatedEventId', 'UIA_ToolBarControlTypeId',
    'UIA_AnnotationTargetPropertyId', 'UIA_DragDropEffectPropertyId',
    'NavigateDirection_Parent',
    'UIA_IsScrollItemPatternAvailablePropertyId',
    'IUIAutomationElementArray',
    'TextEditChangeType_CompositionFinalized', 'UIA_WindowPatternId',
    'AnnotationType_GrammarError', 'UIA_SelectionPatternId',
    'UIA_PaneControlTypeId', 'IUIAutomationDropTargetPattern',
    'CoalesceEventsOptions_Disabled', 'IUIAutomationTextChildPattern',
    'TextUnit_Character',
    'UIA_IsVirtualizedItemPatternAvailablePropertyId',
    'UIA_SelectionPattern2Id', 'UIA_InvokePatternId',
    'UIA_StyleIdAttributeId',
    'UIA_IsWindowPatternAvailablePropertyId',
    'UIA_IsTextPatternAvailablePropertyId',
    'UIA_FrameworkIdPropertyId', 'CoalesceEventsOptions',
    'UIA_TableItemColumnHeaderItemsPropertyId',
    'IUIAutomationDragPattern', 'ScrollAmount_SmallIncrement',
    'UIA_TransformPattern2Id',
    'AnnotationType_CircularReferenceError',
    'UIA_ListItemControlTypeId',
    'UIA_IsRangeValuePatternAvailablePropertyId',
    'TextEditChangeType', 'IUIAutomationAndCondition',
    'AnnotationType_EditingLockedChange',
    'IUIAutomationPropertyCondition', 'IUIAutomationTreeWalker',
    'UIA_SummaryChangeId', 'UIA_ScrollPatternId',
    'DockPosition_Right', 'LiveSetting', 'IUIAutomation',
    'UIA_SplitButtonControlTypeId',
    'UIA_IsStylesPatternAvailablePropertyId',
    'UIA_HelpTextPropertyId', 'UIA_Transform2ZoomLevelPropertyId',
    'UIA_RangeValueValuePropertyId', 'UIA_StylesShapePropertyId',
    'IAccessible', 'IUIAutomationTransformPattern',
    'UIA_OptimizeForVisualContentPropertyId',
    'IRawElementProviderSimple', 'HeadingLevel2',
    'ScrollAmount_LargeIncrement',
    'UIA_SelectionIsSelectionRequiredPropertyId',
    'WindowVisualState_Normal', 'UIA_ToggleToggleStatePropertyId',
    'UIA_GridRowCountPropertyId',
    'UIA_ScrollVerticalViewSizePropertyId',
    'UIA_StylesStyleIdPropertyId',
    'UIA_IsObjectModelPatternAvailablePropertyId',
    'UIA_EditControlTypeId', 'ProviderOptions_NonClientAreaProvider',
    'UIA_SelectionCanSelectMultiplePropertyId',
    'IUIAutomationTableItemPattern', 'UIA_FullDescriptionPropertyId',
    'ConnectionRecoveryBehaviorOptions_Enabled',
    'UIA_TextFlowDirectionsAttributeId',
    'UIA_DropTarget_DragLeaveEventId',
    'IUIAutomationMultipleViewPattern',
    'UIA_IsInvokePatternAvailablePropertyId',
    'TreeTraversalOptions_PostOrder', 'UIA_FontSizeAttributeId',
    'IUIAutomationValuePattern', 'UIA_IndentationLeadingAttributeId',
    'IUIAutomationBoolCondition', 'IUIAutomation5',
    'UIA_DragGrabbedItemsPropertyId', 'UIA_FillColorPropertyId',
    'NotificationProcessing', 'UIA_IsPasswordPropertyId',
    'UIA_LegacyIAccessibleValuePropertyId',
    'UIA_IsTextChildPatternAvailablePropertyId',
    'AnnotationType_TrackChanges', 'AnnotationType_InsertionChange',
    'NotificationKind_ItemRemoved',
    'UIA_IsDropTargetPatternAvailablePropertyId',
    'UIA_ToolTipControlTypeId', 'StyleId_Quote',
    'UIA_Invoke_InvokedEventId', 'UIA_LabeledByPropertyId',
    'AutomationElementMode_Full', 'OrientationType_Vertical',
    'UIA_IsActiveAttributeId', 'ScrollAmount_NoAmount',
    'NotificationProcessing_ImportantCurrentThenMostRecent',
    'UIA_VisualEffectsPropertyId',
    'SynchronizedInputType_RightMouseDown',
    'AnnotationType_AdvancedProofingIssue',
    'UIA_IsTableItemPatternAvailablePropertyId',
    'IUIAutomationTextRangeArray', 'StyleId_Custom',
    'StyleId_Emphasis', 'UIA_ClassNamePropertyId',
    'UIA_IsTransformPatternAvailablePropertyId',
    'UIA_IsItemContainerPatternAvailablePropertyId',
    'UIA_OutlineThicknessPropertyId',
    'SynchronizedInputType_LeftMouseDown',
    'IUIAutomationGridItemPattern',
    'PropertyConditionFlags_IgnoreCase',
    'IUIAutomationProxyFactoryMapping', 'UIA_TreeItemControlTypeId',
    'WindowInteractionState_NotResponding',
    'UIA_IsDockPatternAvailablePropertyId',
    'UIA_ScrollVerticalScrollPercentPropertyId',
    'UIA_FontNameAttributeId',
    'UIA_IsTextPattern2AvailablePropertyId', 'UIA_TableItemPatternId',
    'UIA_StylesFillPatternColorPropertyId',
    'StructureChangeType_ChildrenReordered', 'WindowVisualState',
    'UIA_StylesPatternId', 'UIA_SpreadsheetItemPatternId',
    'UIA_ButtonControlTypeId', 'NavigateDirection_PreviousSibling',
    'UIA_ValueValuePropertyId',
    'IUIAutomationSynchronizedInputPattern',
    'UIA_IsHiddenAttributeId', 'AnnotationType_Footer',
    'UIA_RangeValueSmallChangePropertyId', 'UIA_LinkAttributeId',
    'IUIAutomationElement5', 'ProviderOptions_ServerSideProvider',
    'TextUnit_Page', 'SupportedTextSelection_None',
    'UIA_OverlineColorAttributeId',
    'UIA_AfterParagraphSpacingAttributeId',
    'UIA_AriaPropertiesPropertyId', 'TextUnit_Line',
    'UIA_IsSubscriptAttributeId',
    'UIA_MultipleViewCurrentViewPropertyId',
    'UIA_TextEdit_ConversionTargetChangedEventId',
    'UIA_ItemStatusPropertyId', 'UIA_LevelPropertyId', 'ZoomUnit',
    'UIA_FlowsFromPropertyId', 'UIA_CapStyleAttributeId',
    'UIA_DropTargetDropTargetEffectPropertyId', 'UIA_DragPatternId',
    'UIA_MainLandmarkTypeId', 'IUIAutomationProxyFactory',
    'UIA_IsTablePatternAvailablePropertyId',
    'TextEditChangeType_AutoComplete',
    'UIA_BeforeParagraphSpacingAttributeId', 'IUIAutomationElement2',
    'IUIAutomationCondition', 'HeadingLevel5', 'UIA_DockPatternId',
    'UIA_TransformCanRotatePropertyId', 'IUIAutomationTextPattern2',
    'UIA_IsTogglePatternAvailablePropertyId',
    'AnnotationType_DataValidationError',
    'UIA_BoundingRectanglePropertyId', 'DockPosition_Fill',
    'UIA_IsOffscreenPropertyId', 'PropertyConditionFlags',
    'UIA_TableRowOrColumnMajorPropertyId',
    'UIA_VirtualizedItemPatternId', 'HeadingLevel3',
    'AnnotationType_Highlighted', 'NotificationKind_ItemAdded',
    'UIA_ControllerForPropertyId', 'StyleId_Heading2',
    'UIA_HeaderControlTypeId', 'AnnotationType_Sensitive',
    'UIA_ToolTipOpenedEventId',
    'UIA_IsExpandCollapsePatternAvailablePropertyId',
    'WindowVisualState_Maximized', 'RowOrColumnMajor_Indeterminate',
    'UIA_IsSpreadsheetItemPatternAvailablePropertyId',
    'UIA_MultipleViewPatternId',
    'UIA_IsLegacyIAccessiblePatternAvailablePropertyId', 'Polite',
    'AnnotationType_Comment', 'UIA_OverlineStyleAttributeId',
    'UIA_SearchLandmarkTypeId', 'TextEditChangeType_None',
    'IUIAutomationTextPattern', 'WindowVisualState_Minimized',
    'UIA_IsDataValidForFormPropertyId',
    'UIA_Text_TextSelectionChangedEventId',
    'UIA_BulletStyleAttributeId', 'UIA_InputReachedTargetEventId',
    'ProviderOptions_UseComThreading',
    'IUIAutomationStructureChangedEventHandler', 'StyleId_Title',
    'IUIAutomationSpreadsheetItemPattern', 'TextUnit_Format',
    'UIA_NamePropertyId', 'UIA_Selection2ItemCountPropertyId',
    'UIA_ScrollHorizontalScrollPercentPropertyId',
    'IUIAutomationLegacyIAccessiblePattern',
    'UIA_CalendarControlTypeId', 'UIA_AnnotationObjectsPropertyId',
    'IUIAutomationPropertyChangedEventHandler',
    'UIA_SynchronizedInputPatternId', 'OrientationType_None',
    'UIA_IsAnnotationPatternAvailablePropertyId',
    'UIA_WindowWindowVisualStatePropertyId',
    'UIA_DataGridControlTypeId', 'UIA_AriaRolePropertyId',
    'UIA_AutomationFocusChangedEventId', 'UIA_IsReadOnlyAttributeId',
    'TreeScope_Descendants', 'IUIAutomationTextRange', 'TreeScope',
    'UIA_ValueIsReadOnlyPropertyId',
    'ProviderOptions_ClientSideProvider', 'ScrollAmount',
    'UIA_SpreadsheetItemFormulaPropertyId', 'TreeScope_Subtree',
    'UIA_DescribedByPropertyId', 'IUIAutomationScrollPattern',
    'UIA_RangeValueMaximumPropertyId', 'UIA_FlowsToPropertyId',
    'UIA_TextPattern2Id', 'AutomationElementMode',
    'UIA_SelectionItem_ElementAddedToSelectionEventId',
    'UIA_DropTarget_DroppedEventId', 'NotificationKind',
    'SynchronizedInputType_RightMouseUp', 'IUIAutomationNotCondition',
    'UIA_LegacyIAccessibleHelpPropertyId', 'UIA_ItemTypePropertyId',
    'AnnotationType_Unknown', 'UIA_WindowIsModalPropertyId',
    'UIA_TogglePatternId', 'StyleId_Heading5', 'IUIAutomationElement',
    'IUIAutomationElement3', 'TreeTraversalOptions_LastToFirstOrder',
    'TreeScope_None', 'UIA_MenuOpenedEventId',
    'UIA_WindowWindowInteractionStatePropertyId',
    'AnnotationType_DeletionChange', 'UIA_GridPatternId',
    'UIA_IsDialogPropertyId',
    'UIA_SelectionItem_ElementRemovedFromSelectionEventId',
    'UIA_CenterPointPropertyId', 'UIA_ImageControlTypeId',
    'NotificationProcessing_CurrentThenMostRecent',
    'StyleId_Heading8',
    'IUIAutomationTextEditTextChangedEventHandler',
    'StyleId_Heading7', 'ToggleState_On',
    'UIA_Transform2CanZoomPropertyId',
    'WindowInteractionState_BlockedByModalWindow',
    'WindowInteractionState', 'UIA_StylesStyleNamePropertyId',
    'UIA_SpreadsheetPatternId', 'IUIAutomationElement9',
    'TreeScope_Element', 'UIA_ForegroundColorAttributeId',
    'NavigateDirection', 'UIA_IsContentElementPropertyId',
    'UIA_ScrollBarControlTypeId', 'ExtendedProperty',
    'UIA_AnnotationDateTimePropertyId', 'UIA_AccessKeyPropertyId',
    'UIA_TransformCanResizePropertyId',
    'UIA_Selection_InvalidatedEventId', 'UIA_ObjectModelPatternId',
    'SynchronizedInputType_KeyDown',
    'ExpandCollapseState_PartiallyExpanded',
    'UIA_Text_TextChangedEventId', 'AutomationElementMode_None',
    'UIA_OutlineStylesAttributeId',
    'ProviderOptions_UseClientCoordinates',
    'UIA_UnderlineColorAttributeId', 'UIA_TablePatternId',
    'UIA_SpreadsheetItemAnnotationTypesPropertyId',
    'UIA_IsMultipleViewPatternAvailablePropertyId',
    'UIA_AutomationPropertyChangedEventId',
    'UIA_NavigationLandmarkTypeId',
    'UIA_IsDragPatternAvailablePropertyId',
    'CoalesceEventsOptions_Enabled', 'ToggleState',
    'IUIAutomationElement8', 'HeadingLevel9',
    'ScrollAmount_SmallDecrement', 'UIA_AsyncContentLoadedEventId',
    'UIA_BackgroundColorAttributeId', 'DockPosition_None',
    'UIA_ProcessIdPropertyId', 'ZoomUnit_LargeDecrement',
    'UIA_SpreadsheetItemAnnotationObjectsPropertyId',
    'AnnotationType_Footnote',
    'UIA_IsValuePatternAvailablePropertyId',
    'UIA_SizeOfSetPropertyId',
    'UIA_IsSelectionPatternAvailablePropertyId',
    'UIA_ActiveTextPositionChangedEventId',
    'ExpandCollapseState_Collapsed', 'UIA_StatusBarControlTypeId',
    'IUIAutomationDockPattern', 'RowOrColumnMajor',
    'UIA_DragIsGrabbedPropertyId', 'IUIAutomationTextRange2',
    'UIA_NotificationEventId', 'HeadingLevel7',
    'UIA_TransformPatternId',
    'UIA_LegacyIAccessibleKeyboardShortcutPropertyId',
    'RowOrColumnMajor_RowMajor', 'UIA_ClickablePointPropertyId',
    'UIA_IsItalicAttributeId', 'UIA_LegacyIAccessibleNamePropertyId',
    'Off', 'IUIAutomation6', 'ExpandCollapseState',
    'UIA_LandmarkTypePropertyId', 'UIA_DataItemControlTypeId',
    'UIA_CulturePropertyId',
    'UIA_Selection2FirstSelectedItemPropertyId',
    'IUIAutomationCacheRequest', 'AnnotationType_SpellingError',
    'UIA_SelectionItemPatternId', 'UIA_TitleBarControlTypeId',
    'HeadingLevel4', 'IUIAutomationElement6',
    'UIA_ScrollVerticallyScrollablePropertyId',
    'IUIAutomationVirtualizedItemPattern',
    'UIA_NativeWindowHandlePropertyId', 'AnnotationType_FormatChange',
    'UIA_RangeValueLargeChangePropertyId',
    'UIA_SayAsInterpretAsMetadataId',
    'UIA_Selection2LastSelectedItemPropertyId',
    'UIA_StylesFillPatternStylePropertyId',
    'AnnotationType_ExternalChange', 'UIA_AnnotationAuthorPropertyId',
    'NotificationProcessing_ImportantAll',
    'UIA_PositionInSetPropertyId', 'ExpandCollapseState_LeafNode',
    'IUIAutomationSpreadsheetPattern',
    'UIA_InputReachedOtherElementEventId',
    'UIA_MarginTrailingAttributeId',
    'ProviderOptions_OverrideProvider',
    'UIA_StrikethroughColorAttributeId',
    'UIA_TableColumnHeadersPropertyId',
    'UIA_GridItemColumnSpanPropertyId', 'UIA_RuntimeIdPropertyId',
    'UIA_HasKeyboardFocusPropertyId', 'UIA_TextControlTypeId',
    'UIA_RadioButtonControlTypeId', 'UIA_CaretBidiModeAttributeId',
    'UIA_ControlTypePropertyId', 'UIA_LiveRegionChangedEventId',
    'UIA_LegacyIAccessibleStatePropertyId', 'UIA_ValuePatternId',
    'UIA_AnnotationPatternId',
    'UIA_AnnotationAnnotationTypeNamePropertyId', 'HeadingLevel6',
    'UIA_TextEdit_TextChangedEventId', 'TreeScope_Children',
    'IUIAutomation3', 'UIA_IsGridPatternAvailablePropertyId',
    'SupportedTextSelection_Single',
    'UIA_ProviderDescriptionPropertyId',
    'UIA_StylesExtendedPropertiesPropertyId',
    'TextEditChangeType_AutoCorrect', 'AnnotationType_FormulaError',
    'StyleId_Heading4', 'WindowInteractionState_Closing',
    'TextEditChangeType_Composition', 'NavigateDirection_LastChild',
    'UIA_IsSpreadsheetPatternAvailablePropertyId', 'Library',
    'TextPatternRangeEndpoint_End', 'StyleId_Heading9',
    'NotificationKind_ActionCompleted', 'UIA_IsEnabledPropertyId',
    'OrientationType_Horizontal', 'UIA_GridItemRowPropertyId',
    'SynchronizedInputType_LeftMouseUp', 'UIA_CustomLandmarkTypeId',
    'UIA_MarginTopAttributeId', 'UIA_ToolTipClosedEventId',
    'UIA_IsControlElementPropertyId', 'IUIAutomationTablePattern',
    'UIA_AnnotationTypesAttributeId', 'UIA_LiveSettingPropertyId',
    'UIA_MenuBarControlTypeId', 'StyleId_BulletedList',
    'UIA_IsCustomNavigationPatternAvailablePropertyId',
    'UIA_IndentationFirstLineAttributeId',
    'UIA_DropTargetDropTargetEffectsPropertyId',
    'UIA_AppBarControlTypeId', 'UIA_AcceleratorKeyPropertyId',
    'UIA_Selection2CurrentSelectedItemPropertyId',
    'UIA_UnderlineStyleAttributeId',
    'WindowInteractionState_ReadyForUserInteraction',
    'UIA_ExpandCollapsePatternId', 'DockPosition_Bottom',
    'UIA_FillTypePropertyId', 'IUIAutomationTogglePattern',
    'NavigateDirection_NextSibling', 'StyleId_Heading6',
    'UIA_ExpandCollapseExpandCollapseStatePropertyId',
    'UIA_StyleNameAttributeId', 'UIA_WindowCanMinimizePropertyId',
    'AnnotationType_Header',
    'UIA_IsTextEditPatternAvailablePropertyId', 'TextUnit_Word',
    'UIA_Drag_DragCancelEventId', 'AnnotationType_Endnote',
    'UIA_LegacyIAccessibleDefaultActionPropertyId',
    'UIA_MultipleViewSupportedViewsPropertyId', 'TreeScope_Ancestors',
    'UIA_SemanticZoomControlTypeId', 'TextPatternRangeEndpoint',
    'UIA_DropTarget_DragEnterEventId', 'StyleId_Normal',
    'UiaChangeInfo', 'IUIAutomationRangeValuePattern',
    'UIA_StylesFillColorPropertyId',
    'AnnotationType_ConflictingChange', 'HeadingLevel1',
    'UIA_MenuModeEndEventId',
    'StructureChangeType_ChildrenBulkRemoved',
    'PropertyConditionFlags_MatchSubstring',
    'IUIAutomationAnnotationPattern', 'UIA_MenuModeStartEventId',
    'HeadingLevel8', 'ProviderOptions_ProviderOwnsSetFocus',
    'WindowInteractionState_Running', 'NotificationKind_Other',
    'UIA_AnnotationAnnotationTypeIdPropertyId',
    'UIA_RangeValuePatternId', 'IUIAutomationTextEditPattern',
    'UIA_SpinnerControlTypeId', 'UIA_MenuItemControlTypeId',
    'ZoomUnit_LargeIncrement', 'UIA_InputDiscardedEventId',
    'TextPatternRangeEndpoint_Start', 'ToggleState_Off',
    'UIA_LocalizedLandmarkTypePropertyId',
    'IUIAutomationItemContainerPattern',
    'UIA_LegacyIAccessibleChildIdPropertyId', 'TextUnit_Paragraph',
    'UIA_LineSpacingAttributeId', 'StyleId_Subtitle',
    'UIA_AnnotationTypesPropertyId', 'StructureChangeType_ChildAdded',
    'UIA_SizePropertyId', 'UIA_ScrollItemPatternId',
    'NotificationProcessing_All', 'UIA_Drag_DragCompleteEventId',
    'UIA_IsKeyboardFocusablePropertyId', 'UIA_TabControlTypeId',
    'IUIAutomationElement4', 'RowOrColumnMajor_ColumnMajor',
    'UIA_TreeControlTypeId', 'TextUnit_Document',
    'UIA_ChangesEventId', 'UIA_LegacyIAccessiblePatternId',
    'ProviderOptions', 'UIA_LegacyIAccessibleDescriptionPropertyId',
    'UIA_GridItemColumnPropertyId', 'UIA_TextChildPatternId',
    'UIA_SelectionActiveEndAttributeId', 'ZoomUnit_NoAmount',
    'StructureChangeType', 'StyleId_Heading3',
    'AnnotationType_Author', 'IUIAutomationGridPattern',
    'UIA_TableControlTypeId', 'UIA_MarginBottomAttributeId',
    'NavigateDirection_FirstChild', 'IUIAutomationEventHandler',
    'StructureChangeType_ChildrenInvalidated',
    'UIA_WindowCanMaximizePropertyId', 'UIA_AutomationIdPropertyId',
    'DockPosition', 'UIA_DockDockPositionPropertyId',
    'IUIAutomationStylesPattern', 'typelib_path',
    'UIA_CustomControlTypeId', 'AnnotationType_UnsyncedChange',
    'NotificationKind_ActionAborted', 'ScrollAmount_LargeDecrement',
    'ConnectionRecoveryBehaviorOptions',
    'UIA_HeaderItemControlTypeId', 'UIA_ListControlTypeId',
    'SupportedTextSelection_Multiple',
    'UIA_LocalizedControlTypePropertyId', 'AnnotationType_MoveChange',
    'UIA_TableRowHeadersPropertyId',
    'UIA_IsSelectionItemPatternAvailablePropertyId',
    'IUIAutomationChangesEventHandler', 'OrientationType',
    'UIA_TabsAttributeId',
    'UIA_ScrollHorizontallyScrollablePropertyId',
    'IUIAutomationTextRange3',
    'ConnectionRecoveryBehaviorOptions_Disabled',
    'UIA_TabItemControlTypeId', 'UIA_FormLandmarkTypeId',
    'UIA_FontWeightAttributeId',
    'ProviderOptions_HasNativeIAccessible',
    'UIA_AnnotationObjectsAttributeId', 'UIA_StructureChangedEventId',
    'SynchronizedInputType',
    'UIA_SelectionItem_ElementSelectedEventId',
    'ProviderOptions_RefuseNonClientSupport',
    'UIA_SystemAlertEventId', 'TreeTraversalOptions_Default',
    'TreeTraversalOptions', 'UIA_GridItemContainingGridPropertyId',
    'IUIAutomation2', 'StyleId_NumberedList', 'DockPosition_Top',
    'StructureChangeType_ChildrenBulkAdded',
    'IUIAutomationSelectionPattern',
    'UIA_TableItemRowHeaderItemsPropertyId',
    'UIA_WindowIsTopmostPropertyId', 'UIA_SeparatorControlTypeId',
    'UIA_Transform2ZoomMaximumPropertyId',
    'IUIAutomationSelectionPattern2', 'UIA_IsPeripheralPropertyId',
    'IUIAutomationActiveTextPositionChangedEventHandler',
    'HeadingLevel_None', 'UIA_ProgressBarControlTypeId',
    'IUIAutomationProxyFactoryEntry', 'UIA_GridItemRowSpanPropertyId',
    'ExpandCollapseState_Expanded', 'PropertyConditionFlags_None',
    'Assertive', 'UIA_GroupControlTypeId', 'DockPosition_Left',
    'UIA_RotationPropertyId', 'IUIAutomationNotificationEventHandler',
    'UIA_IsSynchronizedInputPatternAvailablePropertyId',
    'UIA_GridItemPatternId', 'IUIAutomationCustomNavigationPattern',
    'UIA_ThumbControlTypeId', 'IUIAutomationTransformPattern2',
    'UIA_Window_WindowOpenedEventId', 'IUIAutomationOrCondition',
    'UIA_MenuClosedEventId', 'IUIAutomation4',
    'UIA_IsSuperscriptAttributeId',
    'IUIAutomationFocusChangedEventHandler',
    'NotificationProcessing_MostRecent',
    'UIA_LegacyIAccessibleRolePropertyId',
    'UIA_IsScrollPatternAvailablePropertyId',
    'SynchronizedInputType_KeyUp',
    'IUIAutomationExpandCollapsePattern', 'UIA_WindowControlTypeId',
    'UIA_SliderControlTypeId', 'UIA_GridColumnCountPropertyId',
    'UIA_TextPatternId', 'IUIAutomationEventHandlerGroup',
    'UIA_StrikethroughStyleAttributeId',
    'UIA_LegacyIAccessibleSelectionPropertyId',
    'UIA_SelectionItemSelectionContainerPropertyId',
    'TreeScope_Parent', 'UIA_Drag_DragStartEventId',
    'UIA_IsTransformPattern2AvailablePropertyId',
    'ToggleState_Indeterminate', 'UIA_HeadingLevelPropertyId',
    'UIA_IndentationTrailingAttributeId', 'UIA_ComboBoxControlTypeId',
    'UIA_HyperlinkControlTypeId',
    'NotificationProcessing_ImportantMostRecent',
    'ZoomUnit_SmallDecrement',
    'UIA_ScrollHorizontalViewSizePropertyId',
    'UIA_DragDropEffectsPropertyId',
    'UIA_Transform2ZoomMinimumPropertyId', 'TextUnit',
    'UIA_AnimationStyleAttributeId',
    'UIA_IsSelectionPattern2AvailablePropertyId', 'StyleId_Heading1',
    'AnnotationType_Mathematics', 'UIA_ItemContainerPatternId',
    'UIA_Window_WindowClosedEventId',
    'UIA_IsGridItemPatternAvailablePropertyId', 'CUIAutomation',
    'IUIAutomationScrollItemPattern', 'IUIAutomationElement7',
    'UIA_TextEditPatternId', 'CUIAutomation8',
    'UIA_SelectionItemIsSelectedPropertyId', 'UIA_MenuControlTypeId',
    'UIA_CaretPositionAttributeId', 'IUIAutomationObjectModelPattern',
    'IUIAutomationInvokePattern', 'IUIAutomationSelectionItemPattern',
    'UIA_OrientationPropertyId', 'UIA_DropTargetPatternId',
    'UIA_SelectionSelectionPropertyId', 'ZoomUnit_SmallIncrement',
    'UIA_CustomNavigationPatternId', 'UIA_CultureAttributeId',
    'UIA_CheckBoxControlTypeId', 'StructureChangeType_ChildRemoved'
]

