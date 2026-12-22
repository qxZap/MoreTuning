// QX.Build makes our panel widgets, QX.Shot renders them to a png. Editor only; the plugin fills them in the game.
//   W_QX_Panel  the frame: Frame, Drag, Title, Subtitle, Tab0..Tab5, Toggle, ResetAll, Confirm, Back, Cards   (reused by every mod's panel)
//   W_QX_Axle   one card per axle: Title, Tag, Copy, Paste, three views of its wheels, Rows
//   W_QX_Row    one setting: Label, Value, Minus, Plus, Reset, Bar (0..1)                  (reused)
//   W_QX_Card   a plain card: Size, Title, Rows                                            (reused)
//   W_QX_Choice one setting picked from up to 8 buttons: Label, C0..C7, C<i>Label          (reused; on/off too)
//   W_QX_Swatches  one colour: Label, Value, S0..S12 (S0 = none), M0..M12 the ring         (reused)
//   W_QX_Plate  the licence plate as it will look: Edge, Blank, Band, Words, and Entry to type it
// The game scales its UI so a 1920x1080 screen is about 3333 units wide (measured 12-22): everything is drawn at SCALE.
#include "Modules/ModuleManager.h"
#include "WidgetBlueprint.h"
#include "Blueprint/WidgetTree.h"
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Components/Border.h"
#include "Components/BorderSlot.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/EditableTextBox.h"
#include "Components/HorizontalBox.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/ScaleBox.h"
#include "Components/ScrollBox.h"
#include "Components/ScrollBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Font.h"
#include "Engine/FontFace.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Slate/WidgetRenderer.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "UObject/SavePackage.h"
#include "HAL/IConsoleManager.h"
#include "D:/MTLiveMap/mt_loader/plugins/qx_parts.hpp"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, UiCook, "UiCook");

namespace {
const TCHAR* DIR = TEXT("/Game/QXPanel");
const TCHAR* ART = TEXT("D:/MT/MoreTuning/SuspensionPanel/art/");
const FLinearColor BG(0.010f, 0.011f, 0.014f, 0.93f), CARD(0.030f, 0.033f, 0.040f, 1.f), LINE(0.10f, 0.11f, 0.13f, 1.f),
	TEXTC(0.90f, 0.91f, 0.93f, 1.f), DIM(0.42f, 0.45f, 0.50f, 1.f), ACC(1.0f, 0.38f, 0.04f, 1.f);
const float SCALE = 1.4f;
UFont* Font;

bool Save(UObject* A) {
	UPackage* P = A->GetOutermost(); P->MarkPackageDirty();
	FSavePackageArgs S; S.TopLevelFlags = RF_Public | RF_Standalone;
	bool Ok = UPackage::SavePackage(P, A, *FPackageName::LongPackageNameToFilename(P->GetName(), FPackageName::GetAssetPackageExtension()), S);
	UE_LOG(LogTemp, Display, TEXT("QX saved %s : %d"), *P->GetName(), Ok);
	return Ok;
}
// The game's own font at the game's own path: a stand-in with an engine face, for the preview. Never shipped.
UFont* MakeFont() {
	const TCHAR* Pkg = TEXT("/Game/UI/Font/Nanum_SquareRound/NanumSquareRound_Font");
	if (UFont* Old = LoadObject<UFont>(nullptr, Pkg, nullptr, LOAD_NoWarn | LOAD_Quiet)) return Old;
	UFont* F = NewObject<UFont>(CreatePackage(Pkg), TEXT("NanumSquareRound_Font"), RF_Public | RF_Standalone);
	F->FontCacheType = EFontCacheType::Runtime;
	UFont* R = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto"));
	F->CompositeFont = *R->GetCompositeFont();
	for (FTypefaceEntry& E : F->CompositeFont.DefaultTypeface.Fonts) if (E.Name == TEXT("Bold")) E.Name = TEXT("ExtraBold");
	FAssetRegistryModule::AssetCreated(F); Save(F);
	return F;
}
UTexture2D* Tex(const TCHAR* Name, const TCHAR* File) {
	FString Path = FString(ART) + File;
	if (!FPaths::FileExists(Path)) Path = FString(ART) + TEXT("placeholder_") + File;
	FImage Im; if (!FImageUtils::LoadImage(*Path, Im)) { UE_LOG(LogTemp, Error, TEXT("QX no image %s"), *Path); return nullptr; }
	if (Im.SizeX > 256) { FImage Small; Im.ResizeTo(Small, 256, 256, ERawImageFormat::BGRA8, EGammaSpace::sRGB); Im = MoveTemp(Small); }
	Im.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
	UPackage* P = CreatePackage(*(FString(DIR) / Name));
	UTexture2D* T = NewObject<UTexture2D>(P, Name, RF_Public | RF_Standalone);
	T->Source.Init(Im);
	T->SRGB = true; T->CompressionSettings = TC_EditorIcon; T->LODGroup = TEXTUREGROUP_UI; T->MipGenSettings = TMGS_SimpleAverage; T->NeverStream = true;
	T->PostEditChange(); FAssetRegistryModule::AssetCreated(T); Save(T);
	return T;
}
UWidgetBlueprint* Make(const TCHAR* Name) {
	UPackage* P = CreatePackage(*(FString(DIR) / Name));
	UWidgetBlueprint* B = CastChecked<UWidgetBlueprint>(FKismetEditorUtilities::CreateBlueprint(UUserWidget::StaticClass(), P, Name, BPTYPE_Normal,
		UWidgetBlueprint::StaticClass(), UWidgetBlueprintGeneratedClass::StaticClass()));
	FAssetRegistryModule::AssetCreated(B);
	return B;
}
bool Done(UWidgetBlueprint* B) {
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(B);
	FKismetEditorUtilities::CompileBlueprint(B);
	for (TFieldIterator<FObjectProperty> It(B->GeneratedClass, EFieldIteratorFlags::ExcludeSuper); It; ++It) UE_LOG(LogTemp, Display, TEXT("QX %s.%s"), *B->GetName(), *It->GetName());
	return B->Status != BS_Error && Save(B);
}
// Var = the plugin finds it by this name on the widget's class.
template <class T> T* New(UWidgetTree* W, const TCHAR* Name, bool Var = false) { T* O = W->ConstructWidget<T>(T::StaticClass(), Name); O->bIsVariable = Var; return O; }
UTextBlock* Text(UWidgetTree* W, const TCHAR* Name, const TCHAR* S, int Size, FLinearColor C, bool Bold, bool Var) {
	UTextBlock* T = New<UTextBlock>(W, Name, Var);
	T->SetText(FText::AsCultureInvariant(S)); T->SetColorAndOpacity(FSlateColor(C));
	T->SetFont(FSlateFontInfo(Font, Size, FName(Bold ? TEXT("ExtraBold") : TEXT("Regular"))));
	return T;
}
UButton* Btn(UWidgetTree* W, const TCHAR* Name, const TCHAR* Label, int Size, FMargin Pad) {
	UButton* B = New<UButton>(W, Name, true);
	FButtonStyle S;
	S.SetNormal(FSlateRoundedBoxBrush(FLinearColor(0.07f, 0.075f, 0.09f, 1), 6.f)).SetHovered(FSlateRoundedBoxBrush(FLinearColor(0.14f, 0.15f, 0.18f, 1), 6.f))
	 .SetPressed(FSlateRoundedBoxBrush(ACC, 6.f)).SetDisabled(FSlateRoundedBoxBrush(FLinearColor(0.03f, 0.03f, 0.04f, 1), 6.f)).SetNormalPadding(Pad).SetPressedPadding(Pad);
	B->SetStyle(S);
	B->AddChild(Text(W, *(FString(Name) + TEXT("Label")), Label, Size, TEXTC, false, true));
	return B;
}
UBorder* Box(UWidgetTree* W, const TCHAR* Name, FLinearColor C, float R, FMargin Pad) {
	UBorder* B = New<UBorder>(W, Name); B->SetBrush(FSlateRoundedBoxBrush(C, R)); B->SetPadding(Pad); return B;
}
void Fill(UHorizontalBoxSlot* S) { S->SetSize(FSlateChildSize(ESlateSizeRule::Fill)); S->SetVerticalAlignment(VAlign_Center); }

bool Row() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Row")); UWidgetTree* W = B->WidgetTree;
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Root")); W->RootWidget = V;
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Head")); V->AddChildToVerticalBox(H);
	Fill(H->AddChildToHorizontalBox(Text(W, TEXT("Label"), TEXT("Camber"), 12, DIM, false, true)));
	H->AddChildToHorizontalBox(Text(W, TEXT("Value"), TEXT("0.0"), 14, TEXTC, true, true))->SetVerticalAlignment(VAlign_Center);
	const TCHAR* N[] = {TEXT("Minus"), TEXT("Plus"), TEXT("Reset")}; const TCHAR* L[] = {TEXT("-"), TEXT("+"), TEXT("Stock")};
	for (int i = 0; i < 3; i++) {
		UHorizontalBoxSlot* R = H->AddChildToHorizontalBox(Btn(W, N[i], L[i], i < 2 ? 12 : 10, i < 2 ? FMargin(9, 1) : FMargin(8, 3)));
		R->SetPadding(FMargin(i == 1 ? 4 : 8, 0, 0, 0)); R->SetVerticalAlignment(VAlign_Fill);
	}
	USlider* S = New<USlider>(W, TEXT("Bar"), true);
	FSliderStyle St;
	St.SetNormalBarImage(FSlateRoundedBoxBrush(LINE, 3.f)).SetHoveredBarImage(FSlateRoundedBoxBrush(LINE * 1.6f, 3.f)).SetDisabledBarImage(FSlateRoundedBoxBrush(CARD, 3.f))
	  .SetNormalThumbImage(FSlateRoundedBoxBrush(ACC, 9.f, FVector2D(18, 18))).SetHoveredThumbImage(FSlateRoundedBoxBrush(TEXTC, 9.f, FVector2D(18, 18)))
	  .SetDisabledThumbImage(FSlateRoundedBoxBrush(DIM, 9.f, FVector2D(18, 18))).SetBarThickness(6.f);
	S->SetWidgetStyle(St); S->SetMinValue(0.f); S->SetMaxValue(1.f); S->SetValue(0.5f); S->SetIndentHandle(true);
	V->AddChildToVerticalBox(S)->SetPadding(FMargin(0, 5, 0, 5));
	return Done(B);
}
bool Axle(UTexture2D* Front, UTexture2D* Top, UTexture2D* Side, UTexture2D* Coil) {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Axle")); UWidgetTree* W = B->WidgetTree;
	USizeBox* Z = New<USizeBox>(W, TEXT("Root")); Z->SetWidthOverride(372.f); W->RootWidget = Z;
	UBorder* C = Box(W, TEXT("Card"), CARD, 10.f, FMargin(14, 12)); Z->AddChild(C);
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Column")); C->AddChild(V);
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Head")); V->AddChildToVerticalBox(H);
	H->AddChildToHorizontalBox(Text(W, TEXT("Title"), TEXT("Axle 1"), 16, TEXTC, true, true))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* TS = H->AddChildToHorizontalBox(Text(W, TEXT("Tag"), TEXT("Driven"), 12, ACC, false, true)); Fill(TS); TS->SetPadding(FMargin(10, 2, 0, 0));
	for (const TCHAR* N : {TEXT("Copy"), TEXT("Paste")}) H->AddChildToHorizontalBox(Btn(W, N, N, 10, FMargin(9, 3)))->SetPadding(FMargin(6, 0, 0, 0));
	USizeBox* DZ = New<USizeBox>(W, TEXT("DiagramSize")); DZ->SetHeightOverride(144.f); V->AddChildToVerticalBox(DZ)->SetPadding(FMargin(0, 6, 0, 8));
	UCanvasPanel* D = New<UCanvasPanel>(W, TEXT("Diagram")); DZ->AddChild(D);
	UCanvasPanel* In = nullptr;
	auto View = [&](const TCHAR* N, bool On) {  // one canvas per view, the plugin shows the one that fits the setting
		In = New<UCanvasPanel>(W, N, true); UCanvasPanelSlot* S = D->AddChildToCanvas(In); S->SetAnchors(FAnchors(0, 0, 1, 1)); S->SetOffsets(FMargin(0));
		In->SetVisibility(On ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
	};
	auto At = [&](UWidget* I, float X, float Y, float SX, float SY) { UCanvasPanelSlot* S = In->AddChildToCanvas(I); S->SetAnchors(FAnchors(0.5f, 0.f)); S->SetAlignment(FVector2D(0.5f, 0.5f)); S->SetPosition(FVector2D(X, Y)); S->SetSize(FVector2D(SX, SY)); };
	auto Bar = [&](const TCHAR* N, FLinearColor Col, float Rad, bool Var = false) { UImage* I = New<UImage>(W, N, Var); I->SetBrush(FSlateRoundedBoxBrush(Col, Rad)); return I; };
	auto Wheel = [&](const TCHAR* N, UTexture2D* T, float X, float Y) {
		UImage* I = New<UImage>(W, N, true); I->SetBrushFromTexture(T); I->SetDesiredSizeOverride(FVector2D(132, 132)); I->SetRenderTransformPivot(FVector2D(0.5f, 0.5f)); At(I, X, Y, 132, 132);
	};
	auto Note = [&](const TCHAR* N, const TCHAR* S, float X, float Y) { UTextBlock* T = Text(W, N, S, 10, DIM, false, false); UCanvasPanelSlot* P = In->AddChildToCanvas(T); P->SetAnchors(FAnchors(0.5f, 0.f)); P->SetAlignment(FVector2D(0.5f, 0.5f)); P->SetPosition(FVector2D(X, Y)); P->SetAutoSize(true); };
	// from the front: the road is at y 123, where an upright wheel (59 high from its hub at 64) touches. What is below it is
	// in the ground: covered, but seen through.
	View(TEXT("ViewFront"), true);
	At(Bar(TEXT("Beam"), LINE, 3.f), 0, 64, 176, 7); At(Bar(TEXT("Hub"), LINE, 8.f), 0, 64, 34, 26);
	Wheel(TEXT("WheelL"), Front, -104, 64); Wheel(TEXT("WheelR"), Front, 104, 64);
	At(Bar(TEXT("Ground"), FLinearColor(0.055f, 0.045f, 0.038f, 0.72f), 0.f), 0, 133.5f, 336, 21); At(Bar(TEXT("Road"), TEXTC, 0.f), 0, 123, 336, 2);
	// from above, forward is up: toe
	View(TEXT("ViewTop"), false);
	At(Bar(TEXT("BeamTop"), LINE, 3.f), 0, 72, 176, 7); At(Bar(TEXT("HubTop"), LINE, 8.f), 0, 72, 34, 34);
	Wheel(TEXT("WheelTL"), Top, -104, 72); Wheel(TEXT("WheelTR"), Top, 104, 72); Note(TEXT("NoteTop"), TEXT("Front"), 0, 10);
	// from the side, forward is right: the line is the axis the wheel steers around, caster
	View(TEXT("ViewSide"), false);
	Wheel(TEXT("WheelS"), Side, 0, 64); At(Bar(TEXT("RoadSide"), TEXTC, 0.f), 0, 123, 336, 2);
	UImage* Ax = Bar(TEXT("Axis"), ACC, 2.f, true); Ax->SetRenderTransformPivot(FVector2D(0.5f, 0.5f)); At(Ax, 0, 64, 4, 124); Note(TEXT("NoteSide"), TEXT("Front"), 140, 64);
	// one side's parts, from the front (F) and from above (T): the plugin lays them out from the car's own measurements,
	// white here so that it can light up the one that moves
	D->SetClipping(EWidgetClipping::ClipToBounds);
	for (int i = 0; i < 2; i++) {
		const TCHAR* K = i ? TEXT("T") : TEXT("F");
		auto Nm = [&](const TCHAR* N) { return FString(N) + K; };
		View(i ? TEXT("ViewPartsTop") : TEXT("ViewParts"), false);
		UImage* Wh = New<UImage>(W, *Nm(TEXT("PWheel")), true); Wh->SetBrushFromTexture(i ? Top : Front); Wh->SetRenderTransformPivot(FVector2D(0.5f, 0.5f)); At(Wh, -104, i ? 72 : 80, 165.5f, 165.5f);
		for (const TCHAR* N : {TEXT("PShaft"), TEXT("PArm"), TEXT("PArm2"), TEXT("PUpper"), TEXT("PLower"), TEXT("PCoil")}) {
			UImage* I = Bar(*Nm(N), FLinearColor::White, 3.f, true);
			if (FString(N) == TEXT("PCoil")) I->SetBrushFromTexture(Coil);
			I->SetRenderTransformPivot(FVector2D(0.5f, 0.5f)); At(I, 0, -60, 6, 6);
		}
		for (const TCHAR* N : {TEXT("PGhost"), TEXT("PTopDot"), TEXT("PUpDot"), TEXT("PLowDot"), TEXT("PPivot"), TEXT("PPivot2"), TEXT("PJoint")}) At(Bar(*Nm(N), FLinearColor::White, 6.f, true), 0, -60, 11, 11);
		if (i) Note(TEXT("NotePartsTop"), TEXT("Front"), 140, 8);
	}
	V->AddChildToVerticalBox(New<UVerticalBox>(W, TEXT("Rows"), true));
	return Done(B);
}
bool Panel() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Panel")); UWidgetTree* W = B->WidgetTree;
	UCanvasPanel* Cv = New<UCanvasPanel>(W, TEXT("Root")); Cv->SetVisibility(ESlateVisibility::SelfHitTestInvisible); W->RootWidget = Cv;
	// the plugin places it (and lets it be dragged): off the screen until it has
	UScaleBox* Sz = New<UScaleBox>(W, TEXT("Frame"), true); Sz->SetStretch(EStretch::UserSpecified); Sz->SetUserSpecifiedScale(SCALE); UCanvasPanelSlot* S = Cv->AddChildToCanvas(Sz);
	S->SetAnchors(FAnchors(0, 0)); S->SetAlignment(FVector2D(0, 0)); S->SetPosition(FVector2D(-9000, 0)); S->SetAutoSize(true);
	UBorder* F = Box(W, TEXT("Back0"), BG, 14.f, FMargin(18, 12)); Sz->AddChild(F);
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Column")); F->AddChild(V);
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Head")); V->AddChildToVerticalBox(H)->SetPadding(FMargin(0, 0, 0, 8));
	UButton* Dr = New<UButton>(W, TEXT("Drag"), true);   // the title: hold it to move the panel
	FButtonStyle DS; DS.SetNormal(FSlateRoundedBoxBrush(FLinearColor(0, 0, 0, 0), 6.f)).SetHovered(DS.Normal).SetPressed(DS.Normal)   // no hover look: it is a handle, not a button (the user, 12-22)
		.SetNormalPadding(FMargin(6, 3)).SetPressedPadding(FMargin(6, 3));
	Dr->SetStyle(DS); Dr->SetCursor(EMouseCursor::GrabHand); Fill(H->AddChildToHorizontalBox(Dr));
	UHorizontalBox* DH = New<UHorizontalBox>(W, TEXT("DragRow")); Dr->AddChild(DH);
	Cast<UButtonSlot>(DH->Slot)->SetHorizontalAlignment(HAlign_Left);
	DH->AddChildToHorizontalBox(Text(W, TEXT("Title"), TEXT("Brakes & Suspension"), 19, TEXTC, true, true))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBoxSlot* SS = DH->AddChildToHorizontalBox(Text(W, TEXT("Subtitle"), TEXT(""), 13, DIM, false, true)); SS->SetVerticalAlignment(VAlign_Center); SS->SetPadding(FMargin(14, 3, 30, 0));
	// more axles than fit (a heavy trailer has 18): the plugin shows Left / Right and which axles are in view
	for (const TCHAR* N : {TEXT("Left"), TEXT("Range"), TEXT("Right")}) {
		UWidget* I = N == FString(TEXT("Range")) ? (UWidget*)Text(W, N, TEXT(""), 12, DIM, false, true) : Btn(W, N, N == FString(TEXT("Left")) ? TEXT("<") : TEXT(">"), 13, FMargin(14, 6));
		I->SetVisibility(ESlateVisibility::Collapsed);
		UHorizontalBoxSlot* S1 = H->AddChildToHorizontalBox(I); S1->SetVerticalAlignment(VAlign_Center); S1->SetPadding(FMargin(0, 0, 10, 0));
	}
	UButton* RA = Btn(W, TEXT("ResetAll"), TEXT("Reset all"), 13, FMargin(18, 6)); RA->SetVisibility(ESlateVisibility::Collapsed);
	UHorizontalBoxSlot* RS = H->AddChildToHorizontalBox(RA); RS->SetVerticalAlignment(VAlign_Center); RS->SetPadding(FMargin(0, 0, 8, 0));
	H->AddChildToHorizontalBox(Btn(W, TEXT("Back"), TEXT("Back"), 13, FMargin(18, 6)))->SetVerticalAlignment(VAlign_Center);
	UHorizontalBox* Ts = New<UHorizontalBox>(W, TEXT("Tabs"), true); V->AddChildToVerticalBox(Ts)->SetPadding(FMargin(0, 0, 0, 10));
	for (int i = 0; i < 6; i++) {
		UButton* Tb = Btn(W, *FString::Printf(TEXT("Tab%d"), i), TEXT(""), 12, FMargin(13, 5)); Tb->SetVisibility(ESlateVisibility::Collapsed);
		Ts->AddChildToHorizontalBox(Tb)->SetPadding(FMargin(0, 0, 6, 0));
	}
	UButton* Tg = Btn(W, TEXT("Toggle"), TEXT(""), 12, FMargin(13, 5)); Tg->SetVisibility(ESlateVisibility::Collapsed);
	UHorizontalBoxSlot* TgS = Ts->AddChildToHorizontalBox(Tg); Fill(TgS); TgS->SetHorizontalAlignment(HAlign_Right);
	// "Reset all" asks first, in the place of the tabs
	UHorizontalBox* Cf = New<UHorizontalBox>(W, TEXT("Confirm"), true); Cf->SetVisibility(ESlateVisibility::Collapsed); V->AddChildToVerticalBox(Cf)->SetPadding(FMargin(6, 0, 0, 10));
	Fill(Cf->AddChildToHorizontalBox(Text(W, TEXT("ConfirmText"), TEXT("Reset every axle to stock? This can't be undone."), 13, TEXTC, true, true)));
	UButton* Ys = Btn(W, TEXT("Yes"), TEXT("Reset all"), 12, FMargin(13, 5)); Ys->SetBackgroundColor(FLinearColor(8.f, 0.7f, 0.5f, 1)); Cf->AddChildToHorizontalBox(Ys)->SetPadding(FMargin(12, 0, 6, 0));
	Cf->AddChildToHorizontalBox(Btn(W, TEXT("No"), TEXT("Cancel"), 12, FMargin(13, 5)));
	V->AddChildToVerticalBox(New<UVerticalBox>(W, TEXT("Top"), true));   // what a panel shows above its cards
	USizeBox* MZ = New<USizeBox>(W, TEXT("CardsMax")); MZ->SetMaxDesiredWidth(1524.f); V->AddChildToVerticalBox(MZ);   // four axles; more scroll sideways
	UScrollBox* Sc = New<UScrollBox>(W, TEXT("CardsScroll"), true); Sc->SetOrientation(Orient_Horizontal); MZ->AddChild(Sc);
	Sc->SetConsumeMouseWheel(EConsumeMouseWheel::Always); Sc->SetAnimateWheelScrolling(true); Sc->SetWheelScrollMultiplier(3.f);
	FScrollBarStyle Bs; FSlateRoundedBoxBrush Track(FLinearColor(0.05f, 0.055f, 0.065f, 1), 4.f), Thumb(DIM, 4.f), Hot(ACC, 4.f);
	Bs.SetHorizontalBackgroundImage(Track).SetNormalThumbImage(Thumb).SetHoveredThumbImage(Hot).SetDraggedThumbImage(Hot).SetThickness(8.f);
	Sc->SetWidgetBarStyle(Bs); Sc->SetScrollbarThickness(FVector2D(8, 8)); Sc->SetScrollbarPadding(FMargin(0, 10, 0, 0));
	Sc->AddChild(New<UHorizontalBox>(W, TEXT("Cards"), true));
	return Done(B);
}
bool Card() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Card")); UWidgetTree* W = B->WidgetTree;
	USizeBox* Z = New<USizeBox>(W, TEXT("Size"), true); Z->SetWidthOverride(372.f); W->RootWidget = Z;
	UBorder* C = Box(W, TEXT("Card"), CARD, 10.f, FMargin(14, 12)); Z->AddChild(C);
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Column")); C->AddChild(V);
	V->AddChildToVerticalBox(Text(W, TEXT("Title"), TEXT(""), 16, TEXTC, true, true))->SetPadding(FMargin(0, 0, 0, 8));
	V->AddChildToVerticalBox(New<UVerticalBox>(W, TEXT("Rows"), true));
	return Done(B);
}
bool Choice() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Choice")); UWidgetTree* W = B->WidgetTree;
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Root")); W->RootWidget = H;
	UHorizontalBoxSlot* L = H->AddChildToHorizontalBox(Text(W, TEXT("Label"), TEXT(""), 12, DIM, false, true)); Fill(L); L->SetPadding(FMargin(0, 5, 0, 5));
	for (int i = 0; i < 8; i++) {
		UButton* C = Btn(W, *FString::Printf(TEXT("C%d"), i), TEXT(""), 11, FMargin(11, 4)); C->SetVisibility(ESlateVisibility::Collapsed);
		UHorizontalBoxSlot* P = H->AddChildToHorizontalBox(C); P->SetPadding(FMargin(6, 0, 0, 0)); P->SetVerticalAlignment(VAlign_Center);
	}
	return Done(B);
}
bool Swatches() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Swatches")); UWidgetTree* W = B->WidgetTree;
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Root")); W->RootWidget = V;
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Head")); V->AddChildToVerticalBox(H);
	Fill(H->AddChildToHorizontalBox(Text(W, TEXT("Label"), TEXT(""), 12, DIM, false, true)));
	H->AddChildToHorizontalBox(Text(W, TEXT("Value"), TEXT(""), 12, TEXTC, true, true));
	UHorizontalBox* R = New<UHorizontalBox>(W, TEXT("Strip")); V->AddChildToVerticalBox(R)->SetPadding(FMargin(0, 3, 0, 9));
	for (int i = 0; i < 13; i++) {
		UOverlay* O = New<UOverlay>(W, *FString::Printf(TEXT("O%d"), i), true); R->AddChildToHorizontalBox(O);
		UImage* M = New<UImage>(W, *FString::Printf(TEXT("M%d"), i), true); M->SetBrush(FSlateRoundedBoxBrush(FLinearColor(0, 0, 0, 0), 7.f, ACC, 2.f)); M->SetDesiredSizeOverride(FVector2D(26, 26));
		M->SetVisibility(ESlateVisibility::Collapsed);
		UOverlaySlot* MS = O->AddChildToOverlay(M); MS->SetHorizontalAlignment(HAlign_Fill); MS->SetVerticalAlignment(VAlign_Fill);
		UButton* C = New<UButton>(W, *FString::Printf(TEXT("S%d"), i), true);
		FButtonStyle St; FLinearColor Ln(0.35f, 0.37f, 0.42f, 1);
		// white, tinted by the plugin; "none" is an empty box
		FLinearColor F = i ? FLinearColor::White : FLinearColor(0, 0, 0, 0);
		St.SetNormal(FSlateRoundedBoxBrush(F, 4.f, Ln, i ? 0.f : 1.5f)).SetHovered(FSlateRoundedBoxBrush(F, 4.f, TEXTC, 2.f)).SetPressed(FSlateRoundedBoxBrush(F, 4.f, ACC, 2.f)).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0));
		C->SetStyle(St);
		USizeBox* Z = New<USizeBox>(W, *FString::Printf(TEXT("Z%d"), i)); Z->SetWidthOverride(18.f); Z->SetHeightOverride(18.f);
		UOverlaySlot* CS = O->AddChildToOverlay(Z); CS->SetPadding(FMargin(4)); Z->AddChild(C);
	}
	return Done(B);
}
bool Plate() {
	UWidgetBlueprint* B = Make(TEXT("W_QX_Plate")); UWidgetTree* W = B->WidgetTree;
	UVerticalBox* V = New<UVerticalBox>(W, TEXT("Root")); W->RootWidget = V;
	UBorder* C = Box(W, TEXT("Card"), CARD, 10.f, FMargin(0)); V->AddChildToVerticalBox(C)->SetPadding(FMargin(0, 0, 0, 10));
	USizeBox* Z = New<USizeBox>(W, TEXT("Size")); Z->SetWidthOverride(824.f); Z->SetHeightOverride(180.f); C->AddChild(Z);
	UCanvasPanel* Cv = New<UCanvasPanel>(W, TEXT("Canvas")); Cv->SetClipping(EWidgetClipping::ClipToBounds); Z->AddChild(Cv);
	// all four around the middle: the plugin gives them the fitted plate's own proportions
	auto At = [&](UWidget* I, FVector2D Size) { UCanvasPanelSlot* P = Cv->AddChildToCanvas(I); P->SetAnchors(FAnchors(0.5f, 0.5f)); P->SetAlignment(FVector2D(0.5f, 0.5f)); P->SetPosition(FVector2D(0, 0)); if (Size.X > 0) P->SetSize(Size); else P->SetAutoSize(true); };
	auto Rect = [&](const TCHAR* N, float R, FVector2D Size) { UImage* I = New<UImage>(W, N, true); I->SetBrush(FSlateRoundedBoxBrush(FLinearColor::White, R)); At(I, Size); };
	Rect(TEXT("Edge"), 12.f, FVector2D(520, 148)); Rect(TEXT("Blank"), 8.f, FVector2D(503, 131)); Rect(TEXT("Band"), 6.f, FVector2D(34, 131));
	UTextBlock* T = New<UTextBlock>(W, TEXT("Words"), true); T->SetText(FText::AsCultureInvariant(TEXT("QX 123")));   // the engine's font, as on the car; big, scaled down
	T->SetFont(FSlateFontInfo(LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto")), 72, FName(TEXT("Bold")))); T->SetColorAndOpacity(FSlateColor(FLinearColor::White)); T->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
	At(T, FVector2D(0, 0));
	UHorizontalBox* H = New<UHorizontalBox>(W, TEXT("Typing")); V->AddChildToVerticalBox(H)->SetPadding(FMargin(4, 0, 4, 10));
	H->AddChildToHorizontalBox(Text(W, TEXT("EntryLabel"), TEXT("Plate text"), 13, TEXTC, true, false))->SetVerticalAlignment(VAlign_Center);
	USizeBox* EZ = New<USizeBox>(W, TEXT("EntrySize")); EZ->SetWidthOverride(240.f); UHorizontalBoxSlot* ES = H->AddChildToHorizontalBox(EZ); ES->SetPadding(FMargin(14, 0, 14, 0));
	UEditableTextBox* E = New<UEditableTextBox>(W, TEXT("Entry"), true); EZ->AddChild(E);
	FEditableTextBoxStyle& X = E->WidgetStyle; FSlateFontInfo EF(Font, 15, FName(TEXT("ExtraBold")));
	X.SetBackgroundImageNormal(FSlateRoundedBoxBrush(FLinearColor(0.004f, 0.004f, 0.006f, 1), 6.f, LINE, 1.5f)).SetBackgroundImageHovered(FSlateRoundedBoxBrush(FLinearColor(0.004f, 0.004f, 0.006f, 1), 6.f, DIM, 1.5f))
	 .SetBackgroundImageFocused(FSlateRoundedBoxBrush(FLinearColor(0.004f, 0.004f, 0.006f, 1), 6.f, ACC, 1.5f)).SetForegroundColor(FSlateColor(TEXTC)).SetFocusedForegroundColor(FSlateColor(TEXTC)).SetPadding(FMargin(10, 5));
	X.TextStyle.SetFont(EF).SetColorAndOpacity(FSlateColor(TEXTC));
	H->AddChildToHorizontalBox(Text(W, TEXT("EntryHint"), TEXT("Click and type. A-Z, 0-9 and -, up to 9."), 11, DIM, false, false))->SetVerticalAlignment(VAlign_Center);
	return Done(B);
}
void Build() {
	Font = MakeFont();
	UTexture2D *F = Tex(TEXT("T_QX_WheelFront"), TEXT("wheel_front.png")), *T = Tex(TEXT("T_QX_WheelTop"), TEXT("wheel_top.png")), *S = Tex(TEXT("T_QX_WheelSide"), TEXT("wheel_side.png")), *Co = Tex(TEXT("T_QX_Coilover"), TEXT("coilover_strip.png"));
	bool Ok = F && T && S && Co && Row() && Axle(F, T, S, Co) && Card() && Choice() && Swatches() && Plate() && Panel();
	UE_LOG(LogTemp, Display, TEXT("QX RESULT %s"), Ok ? TEXT("OK") : TEXT("FAILED"));
}
template <class T> T* Part(UUserWidget* U, const TCHAR* N) { return Cast<T>(U->GetWidgetFromName(N)); }
void Render(UUserWidget* P, const FString& Name) {
	FWidgetRenderer R(false);   // the readback applies the gamma
	UTextureRenderTarget2D* RT = FWidgetRenderer::CreateTargetFor(FVector2D(3333, 1745), TF_Bilinear, true);
	RT->ClearColor = FLinearColor(0.18f, 0.2f, 0.22f, 1.f);
	TSharedRef<SWidget> SW = P->TakeWidget();
	for (int i = 0; i < 3; i++) { R.DrawWidget(RT, SW, FVector2D(3333, 1745), 0.1f); FlushRenderingCommands(); }
	FImage Im; FImageUtils::GetRenderTargetImage(RT, Im);
	Im.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
	for (FColor& C : Im.AsBGRA8()) C.A = 255;
	FString Out = FString(TEXT("D:/MT/UiCook/Saved/")) + Name + TEXT(".png");
	UE_LOG(LogTemp, Display, TEXT("QX SHOT %s %d"), *Out, FImageUtils::SaveImageByExtension(*Out, Im));
}
// The panel as the plugin would fill it, in the game's UI units: a 1080p screen.
// a made-up axle with one setting moved, as the plugin's Card::parts draws it
void PoseParts(UUserWidget* X, bool Above, int Tab, float Moved) {
	qx::Setup Stock, S; Stock.driven = S.driven = Moved == 0.f;
	qx::Lit L = qx::L_NONE;
	if (Tab == 3) { S.upIn = Moved; S.upUp = Moved; L = qx::L_UPPER; }
	if (Tab == 4) { if (Above) S.topFwd = Moved; else S.topIn = Moved; S.size = Moved ? 1.2 : 1; L = qx::L_TOP; }
	if (Tab == 5) { if (Above) S.spread = 50 - Moved * 2; else { S.armIn = Moved; S.armUp = -Moved / 2; } L = Above ? qx::L_SPREAD : qx::L_PIVOT; }
	qx::Parts P = qx::layParts(S, Stock, Above, L);
	auto Img = [&](const char* N) { return Part<UImage>(X, *(FString(N) + (Above ? TEXT("T") : TEXT("F")))); };
	auto Ink = [](UImage* I, const float* C) { I->SetColorAndOpacity(FLinearColor(C[0], C[1], C[2], C[3])); };
	for (const qx::Seg& Q : P.seg) {
		UImage* I = Img(Q.name); UCanvasPanelSlot* C = Cast<UCanvasPanelSlot>(I->Slot);
		I->SetVisibility(Q.on ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		C->SetPosition(FVector2D((Q.x0 + Q.x1) / 2, (Q.y0 + Q.y1) / 2)); C->SetSize(FVector2D(Q.w, qx::lengthOf(Q))); I->SetRenderTransformAngle(qx::tiltOf(Q));
		Ink(I, Q.lit ? qx::P_LIT : FCStringAnsi::Strcmp(Q.name, "PCoil") ? qx::P_BAR : qx::P_COIL);
	}
	for (const qx::Dot& Q : P.dot) {
		UImage* I = Img(Q.name); I->SetVisibility(Q.on ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		Cast<UCanvasPanelSlot>(I->Slot)->SetPosition(FVector2D(Q.x, Q.y));
		Ink(I, !FCStringAnsi::Strcmp(Q.name, "PGhost") ? qx::P_GHOST : Q.lit ? qx::P_LIT : qx::P_DOT);
	}
}
void Shot(const TArray<FString>& Args) {
	int Axles = Args.Num() ? FCString::Atoi(*Args[0]) : 2;
	UWorld* World = GEditor->GetEditorWorldContext().World();
	auto Cls = [](const TCHAR* N) { return LoadClass<UUserWidget>(nullptr, *FString::Printf(TEXT("%s/%s.%s_C"), DIR, N, N)); };
	UUserWidget* P = CreateWidget<UUserWidget>(World, Cls(TEXT("W_QX_Panel")));
	Part<UTextBlock>(P, TEXT("Subtitle"))->SetText(FText::FromString(Axles > 2 ? TEXT("Trailer") : TEXT("Cora")));
	auto Arg = [&](int i) { return Args.Num() > i ? FCString::Atoi(*Args[i]) : 0; };
	int Tab = Arg(1), Vw = Arg(2), Ask = Arg(3);
	const TCHAR* Tabs[] = {TEXT("Alignment"), TEXT("Tyres"), TEXT("Brakes"), TEXT("Mounts"), TEXT("Coilover"), TEXT("Arms")};
	for (int i = 0; i < 6; i++) { UButton* Tb = Part<UButton>(P, *FString::Printf(TEXT("Tab%d"), i)); Tb->SetVisibility(ESlateVisibility::Visible); Part<UTextBlock>(P, *FString::Printf(TEXT("Tab%dLabel"), i))->SetText(FText::FromString(Tabs[i])); if (i == Tab) Tb->SetBackgroundColor(FLinearColor(9, 3.2f, 0.4f, 1)); }
	Part<UButton>(P, TEXT("Toggle"))->SetVisibility(ESlateVisibility::Visible); Part<UTextBlock>(P, TEXT("ToggleLabel"))->SetText(FText::FromString(TEXT("Detailed suspension: On")));
	Part<UButton>(P, TEXT("ResetAll"))->SetVisibility(ESlateVisibility::Visible);
	if (Ask) { Part<UButton>(P, TEXT("ResetAll"))->SetVisibility(ESlateVisibility::Collapsed); P->GetWidgetFromName(TEXT("Tabs"))->SetVisibility(ESlateVisibility::Collapsed); P->GetWidgetFromName(TEXT("Confirm"))->SetVisibility(ESlateVisibility::Visible); }
	Cast<UCanvasPanelSlot>(Part<UScaleBox>(P, TEXT("Frame"))->Slot)->SetPosition(FVector2D(900, 40));
	// one made-up car: axle 1 is set up and at half pressure, the others are stock (value and slider place of each)
	struct FSet { const TCHAR* Label; const TCHAR* Value; float At; const TCHAR* Stock; float StockAt; };
	const FSet Sets[6][4] = {
		{{TEXT("Camber"), TEXT("-12.0\u00B0"), 0.471f, TEXT("+0.0\u00B0"), 0.643f}, {TEXT("Toe"), TEXT("+6.0\u00B0"), 0.8f, TEXT("+0.0\u00B0"), 0.5f}, {TEXT("Caster"), TEXT("+7.0\u00B0"), 0.85f, nullptr, 0}, {TEXT("Ackermann"), TEXT("+60 %"), 0.647f, nullptr, 0}},
		{{TEXT("Pressure"), TEXT("1.1 bar"), 0.f, TEXT("2.2 bar"), 0.5f}, {TEXT("Spacer length"), TEXT("+4.0 cm"), 0.52f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Spacer size"), TEXT("x1.00"), 0.2f, TEXT("x1.00"), 0.2f}},
		{{TEXT("Force"), TEXT("120 %"), 0.7f, TEXT("100 %"), 0.5f}, {TEXT("Disc size"), TEXT("116 %"), 0.767f, TEXT("100 %"), 0.5f}, {TEXT("Position"), TEXT("+2.0 cm"), 0.51f, TEXT("+0.0 cm"), 0.5f}},
		{{TEXT("Upper inboard"), TEXT("+5.0 cm"), 0.525f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Upper height"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Lower inboard"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Lower height"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}},
		{{TEXT("Top inboard"), TEXT("+12.0 cm"), 0.56f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Top height"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Top forward"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Size"), TEXT("x1.20"), 0.28f, TEXT("x1.00"), 0.2f}},
		{{TEXT("Pivot inboard"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Pivot height"), TEXT("+0.0 cm"), 0.5f, TEXT("+0.0 cm"), 0.5f}, {TEXT("Mount spacing"), TEXT("+50.0 cm"), 0.333f, TEXT("+50.0 cm"), 0.333f}, {TEXT("Shaft joint"), TEXT("+0.0 cm"), 0.1f, TEXT("+0.0 cm"), 0.1f}}};
	for (int a = 0; a < Axles; a++) {
		UUserWidget* X = CreateWidget<UUserWidget>(World, Cls(TEXT("W_QX_Axle")));
		Cast<UHorizontalBoxSlot>(Part<UHorizontalBox>(P, TEXT("Cards"))->AddChild(X))->SetPadding(FMargin(a ? 12 : 0, 0, 0, 0));
		Part<UTextBlock>(X, TEXT("Title"))->SetText(FText::FromString(FString::Printf(TEXT("Axle %d"), a + 1)));
		if (!a || Axles > 2) Part<UTextBlock>(X, TEXT("Tag"))->SetText(FText::GetEmpty());
		Part<UButton>(X, TEXT("Paste"))->SetVisibility(ESlateVisibility::Collapsed);   // there once something is copied
		const TCHAR* Views[] = {TEXT("ViewFront"), TEXT("ViewTop"), TEXT("ViewSide"), TEXT("ViewParts"), TEXT("ViewPartsTop")};
		if (Vw > 2) PoseParts(X, Vw == 4, Tab, a ? 0.f : Tab == 3 ? 5.f : 12.f);
		for (int i = 0; i < 5; i++) X->GetWidgetFromName(Views[i])->SetVisibility(i == Vw ? ESlateVisibility::SelfHitTestInvisible : ESlateVisibility::Collapsed);
		float Cam = a ? 0.f : -12.f, Sink = a ? 4.f : 14.f, Rd = FMath::DegreesToRadians(FMath::Abs(Cam));  // the plugin's Card::pose
		float Dy = 59 - (59 * FMath::Cos(Rd) + 20.6f * FMath::Sin(Rd)) + Sink;
		for (int i = 0; i < 2; i++) { UImage* I = Part<UImage>(X, i ? TEXT("WheelR") : TEXT("WheelL")); I->SetRenderTransformAngle(i ? Cam : -Cam); I->SetRenderTranslation(FVector2D(0, Dy)); }
		Part<UImage>(X, TEXT("WheelTL"))->SetRenderTransformAngle(a ? 0 : 6); Part<UImage>(X, TEXT("WheelTR"))->SetRenderTransformAngle(a ? 0 : -6); Part<UImage>(X, TEXT("Axis"))->SetRenderTransformAngle(a ? 0 : -7);
		for (const FSet& Q : Sets[Tab]) {
			if (!Q.Label) break;
			if (!Q.Stock && (a || Axles > 2)) continue;   // only on an axle that steers
			UUserWidget* O = CreateWidget<UUserWidget>(World, Cls(TEXT("W_QX_Row")));
			Part<UVerticalBox>(X, TEXT("Rows"))->AddChild(O);
			Part<UTextBlock>(O, TEXT("Label"))->SetText(FText::FromString(Q.Label));
			Part<UTextBlock>(O, TEXT("Value"))->SetText(FText::FromString(a ? Q.Stock : Q.Value));
			Part<USlider>(O, TEXT("Bar"))->SetValue(a ? Q.StockAt : Q.At);
		}
	}
	if (Axles > 4) {
		for (const TCHAR* N : {TEXT("Left"), TEXT("Range"), TEXT("Right")}) P->GetWidgetFromName(N)->SetVisibility(ESlateVisibility::Visible);
		Part<UTextBlock>(P, TEXT("Range"))->SetText(FText::FromString(FString::Printf(TEXT("Axles 1-4 of %d"), Axles)));
	}
	Render(P, FString::Printf(TEXT("panel_%d_%d_%d_%d"), Axles, Tab, Vw, Ask));
}
UClass* Cls2(const TCHAR* N) { return LoadClass<UUserWidget>(nullptr, *FString::Printf(TEXT("%s/%s.%s_C"), DIR, N, N)); }
UUserWidget* NewW(const TCHAR* N) { return CreateWidget<UUserWidget>(GEditor->GetEditorWorldContext().World(), Cls2(N)); }
void Say(UUserWidget* U, const TCHAR* N, const FString& T) { Part<UTextBlock>(U, N)->SetText(FText::FromString(T)); }
UUserWidget* Frame(const TCHAR* Title, const TCHAR* Sub, TArray<FString> Tabs, int On) {
	UUserWidget* P = NewW(TEXT("W_QX_Panel")); Say(P, TEXT("Title"), Title); Say(P, TEXT("Subtitle"), Sub);
	for (int i = 0; i < Tabs.Num(); i++) { FString N = FString::Printf(TEXT("Tab%d"), i); UButton* T = Part<UButton>(P, *N); T->SetVisibility(ESlateVisibility::Visible); Say(P, *(N + TEXT("Label")), Tabs[i]); if (i == On) T->SetBackgroundColor(FLinearColor(9, 3.2f, 0.4f, 1)); }
	Part<UButton>(P, TEXT("ResetAll"))->SetVisibility(ESlateVisibility::Visible);
	Cast<UCanvasPanelSlot>(Part<UScaleBox>(P, TEXT("Frame"))->Slot)->SetPosition(FVector2D(900, 40));
	return P;
}
UVerticalBox* AddCard(UUserWidget* P, const TCHAR* Title, float Width = 372) {
	UUserWidget* C = NewW(TEXT("W_QX_Card")); UHorizontalBox* H = Part<UHorizontalBox>(P, TEXT("Cards")); bool First = !H->GetChildrenCount();
	Cast<UHorizontalBoxSlot>(H->AddChild(C))->SetPadding(FMargin(First ? 0 : 12, 0, 0, 0)); Say(C, TEXT("Title"), Title); Part<USizeBox>(C, TEXT("Size"))->SetWidthOverride(Width);
	return Part<UVerticalBox>(C, TEXT("Rows"));
}
void AddRow(UVerticalBox* V, const TCHAR* L, const TCHAR* Val, float At) { UUserWidget* O = NewW(TEXT("W_QX_Row")); V->AddChild(O); Say(O, TEXT("Label"), L); Say(O, TEXT("Value"), Val); Part<USlider>(O, TEXT("Bar"))->SetValue(At); }
void AddChoice(UVerticalBox* V, const TCHAR* L, TArray<FString> Names, int On) {
	UUserWidget* O = NewW(TEXT("W_QX_Choice")); V->AddChild(O); Cast<UVerticalBoxSlot>(O->Slot)->SetPadding(FMargin(0, 3, 0, 9)); Say(O, TEXT("Label"), L);
	for (int i = 0; i < Names.Num(); i++) { FString N = FString::Printf(TEXT("C%d"), i); UButton* B = Part<UButton>(O, *N); B->SetVisibility(ESlateVisibility::Visible); Say(O, *(N + TEXT("Label")), Names[i]); if (i == On) B->SetBackgroundColor(FLinearColor(9, 3.2f, 0.4f, 1)); }
}
const uint32 PAL[] = {0xFFFFFF, 0x0A0A0A, 0xFFD200, 0xC8102E, 0x0B3D91, 0x006B3F, 0xFF6A00, 0xB0B4BA, 0x10203F, 0xC9A227, 0xFF4FA3, 0x5B2A86};
FLinearColor Pal(int i) { return FLinearColor(FColor((PAL[i] >> 16) & 255, (PAL[i] >> 8) & 255, PAL[i] & 255)); }
void AddSwatches(UVerticalBox* V, const TCHAR* L, const TCHAR* Val, int On, bool None) {
	UUserWidget* O = NewW(TEXT("W_QX_Swatches")); V->AddChild(O); Say(O, TEXT("Label"), L); Say(O, TEXT("Value"), Val);
	for (int i = 0; i < 13; i++) {
		if (!i && !None) O->GetWidgetFromName(TEXT("O0"))->SetVisibility(ESlateVisibility::Collapsed);
		if (i) Part<UButton>(O, *FString::Printf(TEXT("S%d"), i))->SetBackgroundColor(Pal(i - 1));
		if (i == On) O->GetWidgetFromName(*FString::Printf(TEXT("M%d"), i))->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
}
void ShotEcu(const TArray<FString>& Args) {
	int T = Args.Num() ? FCString::Atoi(*Args[0]) : 0;
	UUserWidget* P = Frame(TEXT("ECU Tuning"), TEXT("Cora"), {TEXT("Engine"), TEXT("Overrun"), TEXT("Anti-lag"), TEXT("Exhaust"), TEXT("Pipes")}, T);
	if (T < 4) {
		UVerticalBox* D = AddCard(P, TEXT("Dyno  |  hold H to rev"), 760); UImage* I = NewObject<UImage>(P); UTexture2D* X = FImageUtils::ImportFileAsTexture2D(TEXT("D:/MT/UiCook/Saved/dyno_mock.png"));
		FSlateBrush Br; Br.SetResourceObject(X); Br.ImageSize = FVector2D(732, 446); I->SetBrush(Br); D->AddChild(I);
	}
	if (T == 0) { UVerticalBox* V = AddCard(P, TEXT("Engine"), 440); AddRow(V, TEXT("Ignition timing"), TEXT("0.62"), 0.62f); AddRow(V, TEXT("Fuel map"), TEXT("0.55"), 0.55f); AddRow(V, TEXT("Cooling boost"), TEXT("0.00"), 0); AddRow(V, TEXT("Boost pressure"), TEXT("0.70"), 0.7f); }
	if (T == 1) { UVerticalBox* V = AddCard(P, TEXT("Overrun"), 440); AddRow(V, TEXT("Overrun fuel"), TEXT("0.60"), 0.6f); AddRow(V, TEXT("Overrun retard"), TEXT("0.50"), 0.5f); AddRow(V, TEXT("Pop revs"), TEXT("55 %"), 0.56f); AddChoice(V, TEXT("Limiter"), {TEXT("Fuel cut"), TEXT("Spark cut")}, 1); }
	if (T == 2) { UVerticalBox* V = AddCard(P, TEXT("Anti-lag"), 440); AddChoice(V, TEXT("Anti-lag"), {TEXT("Off"), TEXT("On")}, 1); AddRow(V, TEXT("Anti-lag revs"), TEXT("50 %"), 0.5f); }
	if (T == 3) { UVerticalBox* V = AddCard(P, TEXT("Exhaust"), 440); AddChoice(V, TEXT("Cat delete"), {TEXT("Off"), TEXT("On")}, 1); AddRow(V, TEXT("Back pressure"), TEXT("0.30"), 0.3f); AddChoice(V, TEXT("Wide tips"), {TEXT("Off"), TEXT("On")}, 0); AddChoice(V, TEXT("Twin tips"), {TEXT("Off"), TEXT("On")}, 1); AddRow(V, TEXT("Twin spacing"), TEXT("8 cm"), 0.29f); }
	if (T == 4) for (int i = 0; i < 2; i++) { UVerticalBox* V = AddCard(P, i ? TEXT("Pipe 2") : TEXT("Pipe 1")); AddChoice(V, TEXT("Fires"), {TEXT("Off"), TEXT("On")}, 1); AddRow(V, TEXT("Forward"), TEXT("+0 cm"), 0.5f); AddRow(V, TEXT("Sideways"), i ? TEXT("+4 cm") : TEXT("-4 cm"), i ? 0.54f : 0.46f); AddRow(V, TEXT("Up"), TEXT("+0 cm"), 0.5f); }
	Render(P, FString::Printf(TEXT("ecu_%d"), T));
}
void ShotPlate(const TArray<FString>& Args) {
	bool Us = Args.Num() && Args[0] == TEXT("1");
	UUserWidget* P = Frame(TEXT("License Plate"), TEXT("Cora"), {}, 0);
	Part<UButton>(P, TEXT("ResetAll"))->SetVisibility(ESlateVisibility::Collapsed);   // not on the plates
	UVerticalBox* Top = Part<UVerticalBox>(P, TEXT("Top")); UUserWidget* X = NewW(TEXT("W_QX_Plate")); Top->AddChild(X);
	// the plugin's plateDraw(), for a 46 x 13.1 cm plate
	const float K = 11.3f, Hx = 23, Hz = 6.56f, Edge = 0.75f, Bw = 3, Bh = 2.4f, Size = 6, Tall = 1.6f;
	int Ink = Us ? 4 : 1, Back = 0, Bord = Us ? 4 : 1, Band = Us ? 3 : 4;
	auto Put = [&](const TCHAR* N, float Cx, float Cy, float Sw, float Sh, int C) { UImage* I = Part<UImage>(X, N); I->SetColorAndOpacity(Pal(C)); UCanvasPanelSlot* Q = Cast<UCanvasPanelSlot>(I->Slot); Q->SetPosition(FVector2D(Cx * K, -Cy * K)); Q->SetSize(FVector2D(Sw * K, Sh * K)); };
	Put(TEXT("Edge"), 0, 0, 2 * Hx, 2 * Hz, Bord); Put(TEXT("Blank"), 0, 0, 2 * (Hx - Edge), 2 * (Hz - Edge), Back);
	if (Us) Put(TEXT("Band"), 0, Hz - Edge - Bh / 2, 2 * (Hx - Edge), Bh, Band); else Put(TEXT("Band"), -(Hx - Edge - Bw / 2), 0, Bw, 2 * (Hz - Edge), Band);
	UTextBlock* Wd = Part<UTextBlock>(X, TEXT("Words")); FString Txt = Us ? TEXT("DRIFT-7") : TEXT("QXZAP 123"); Wd->SetText(FText::FromString(Txt)); Wd->SetColorAndOpacity(FSlateColor(Pal(Ink)));
	float Sc = Size * K / 113.f; Wd->SetRenderScale(FVector2D(Sc, Sc * Tall));
	Part<UEditableTextBox>(X, TEXT("Entry"))->SetText(FText::FromString(Txt));
	AddChoice(Top, TEXT("Template"), {TEXT("European"), TEXT("UK Rear"), TEXT("American"), TEXT("Sunshine"), TEXT("Japanese"), TEXT("Racing"), TEXT("Classic"), TEXT("Prestige")}, Us ? 2 : 0);
	UVerticalBox* V = AddCard(P, TEXT("Colours"), 406); AddSwatches(V, TEXT("Text"), Us ? TEXT("Blue") : TEXT("Black"), Ink + 1, false); AddSwatches(V, TEXT("Plate"), TEXT("White"), 1, false); AddSwatches(V, TEXT("Border"), Us ? TEXT("Blue") : TEXT("Black"), Bord + 1, true);
	AddSwatches(V, TEXT("Band"), Us ? TEXT("Red") : TEXT("Blue"), Band + 1, true); AddChoice(V, TEXT("Band position"), {TEXT("Left"), TEXT("Top"), TEXT("Bottom")}, Us ? 1 : 0);
	V = AddCard(P, TEXT("Text & light"), 406); AddRow(V, TEXT("Size"), TEXT("6.0 cm"), 0.43f); AddRow(V, TEXT("Height"), TEXT("x1.60"), 0.3f); AddRow(V, TEXT("Sideways"), TEXT("+0.0 cm"), 0.5f); AddRow(V, TEXT("Up"), TEXT("+0.0 cm"), 0.5f);
	AddChoice(V, TEXT("Light"), {TEXT("Off"), TEXT("Engine on"), TEXT("Always")}, Us ? 2 : 1); AddSwatches(V, TEXT("Light colour"), TEXT("White"), 1, false); for (const TCHAR* N : {TEXT("O2"), TEXT("O9")}) Cast<UUserWidget>(V->GetChildAt(V->GetChildrenCount() - 1))->GetWidgetFromName(N)->SetVisibility(ESlateVisibility::Collapsed);
	Render(P, FString::Printf(TEXT("plate_%d"), Us ? 1 : 0));
}
FAutoConsoleCommand CExit(TEXT("QX.Exit"), TEXT("Close the editor (\"quit\" does not)"), FConsoleCommandDelegate::CreateLambda([] { FPlatformMisc::RequestExit(false); }));
FAutoConsoleCommand CBuild(TEXT("QX.Build"), TEXT("Build the panel widgets"), FConsoleCommandDelegate::CreateStatic(&Build));
FAutoConsoleCommand CShotE(TEXT("QX.ShotEcu"), TEXT("Render the ECU panel"), FConsoleCommandWithArgsDelegate::CreateStatic(&ShotEcu));
FAutoConsoleCommand CShotP(TEXT("QX.ShotPlate"), TEXT("Render the plate panel"), FConsoleCommandWithArgsDelegate::CreateStatic(&ShotPlate));
FAutoConsoleCommand CShot(TEXT("QX.Shot"), TEXT("Render the panel to a png"), FConsoleCommandWithArgsDelegate::CreateStatic(&Shot));
}
