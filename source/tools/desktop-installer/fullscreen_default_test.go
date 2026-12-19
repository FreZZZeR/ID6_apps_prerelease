package main

import (
	"slices"
	"testing"
)

func TestNamedInstallUsesFullscreen(t *testing.T) {
	selected, err := selectMenus([]string{"BoostDeck", "MhdMaps", "ShiftDeck", "SportDeck", "LaunchDeck", "EngineCodes"}, false)
	if err != nil {
		t.Fatal(err)
	}
	full, err := fullScreenSelection(selected)
	if err != nil {
		t.Fatal(err)
	}
	names := []string{}
	for _, app := range full {
		names = append(names, app.name)
	}
	want := []string{"ID6LibraryLab", "ID6FullBoostDeck", "ID6FullMhdMaps", "ID6FullShiftDeck", "ID6FullSportDeck", "ID6FullLaunchDeck", "ID6FullEngineCodes"}
	if !slices.Equal(names, want) {
		t.Fatalf("got %v", names)
	}
}
