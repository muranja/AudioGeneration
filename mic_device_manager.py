#!/usr/bin/env python3
"""
Production-grade System Utility for PipeWire/PulseAudio Card Profile Manipulation.
Allows completely removing (disabling) or restoring (enabling) physical microphone capture
devices at the hardware card profile level.
"""

from __future__ import annotations
import os
import sys
import subprocess
import re
from typing import List, Tuple, Optional, Dict

class MicDeviceManager:
    """
    Manages ALSA soundcard profiles via pactl to completely disable or enable
    microphone capture sources (removing them from active input sources).
    """

    def __init__(self) -> None:
        self.card_name: Optional[str] = None
        self.active_profile: Optional[str] = None
        self.available_profiles: List[str] = []
        self._detect_audio_hardware()

    def _execute_pactl(self, args: List[str]) -> Tuple[int, str, str]:
        """Runs a pactl command safely, returning (exit_code, stdout, stderr)."""
        try:
            result = subprocess.run(
                ["pactl"] + args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False
            )
            return result.returncode, result.stdout.strip(), result.stderr.strip()
        except FileNotFoundError:
            print("Error: 'pactl' utility is not installed. Ensure PulseAudio/PipeWire tools are available.", file=sys.stderr)
            sys.exit(1)

    def _detect_audio_hardware(self) -> None:
        """Parses cards and profiles from pactl list cards."""
        code, stdout, stderr = self._execute_pactl(["list", "cards"])
        if code != 0:
            print(f"Error executing pactl list cards: {stderr}", file=sys.stderr)
            sys.exit(1)

        # Look for card names and profiles
        card_matches = re.finditer(
            r"Name:\s+(alsa_card\.[^\s]+).*?Active Profile:\s+([^\s]+)", 
            stdout, 
            re.DOTALL
        )
        
        # We target the primary alsa_card (e.g. built-in PCI audio)
        for match in card_matches:
            card = match.group(1)
            profile = match.group(2)
            if "pci" in card or "usb" in card or not self.card_name:
                self.card_name = card
                self.active_profile = profile
                break

        if not self.card_name:
            print("Error: No active ALSA audio cards detected.", file=sys.stderr)
            sys.exit(1)

        # Parse available profiles for this card
        card_section_match = re.search(
            fr"Name:\s+{re.escape(self.card_name)}.*?Profiles:(.*?)(?=Active Profile:|\Z)", 
            stdout, 
            re.DOTALL
        )
        if card_section_match:
            profile_lines = card_section_match.group(1).splitlines()
            for line in profile_lines:
                line_strip = line.strip()
                if line_strip and ": " in line_strip:
                    profile_id = line_strip.split(": ")[0].strip()
                    self.available_profiles.append(profile_id)

    def get_status(self) -> Dict[str, str | bool]:
        """Returns the current state of physical mic inputs."""
        # Check if the active profile contains input support
        mic_removed = "input:" not in self.active_profile if self.active_profile else True
        
        # Check pactl list short sources to verify physical inputs
        code, stdout, _ = self._execute_pactl(["list", "short", "sources"])
        has_physical_input = False
        if code == 0:
            for line in stdout.splitlines():
                if "alsa_input." in line and not line.strip().endswith(".monitor"):
                    has_physical_input = True
                    break

        return {
            "card_name": self.card_name or "Unknown",
            "active_profile": self.active_profile or "Unknown",
            "microphone_removed": mic_removed,
            "has_physical_input_active": has_physical_input
        }

    def remove_microphone(self) -> bool:
        """Completely disables/removes physical mic-only sources by selecting output-only profile."""
        if not self.active_profile or not self.card_name:
            return False

        if "input:" not in self.active_profile:
            print(f"Microphone is already removed/disabled. Active profile: {self.active_profile}")
            return True

        # Construct target output-only profile by removing input suffix/prefix
        # E.g. output:analog-stereo+input:analog-stereo -> output:analog-stereo
        target_profile = self.active_profile.split("+")[0]
        if "input" in target_profile:
            # Fallback check if input was first
            parts = self.active_profile.split("+")
            if len(parts) > 1 and "output" in parts[1]:
                target_profile = parts[1]
            else:
                target_profile = "output:analog-stereo" # Generic safe fallback

        if target_profile not in self.available_profiles:
            # Fallback to standard output profiles if exact match isn't present
            fallback = [p for p in self.available_profiles if p.startswith("output:") and "input:" not in p]
            if fallback:
                target_profile = fallback[0]
            else:
                target_profile = "off"

        print(f"Switching card '{self.card_name}' to output-only profile '{target_profile}'...")
        code, _, stderr = self._execute_pactl(["set-card-profile", self.card_name, target_profile])
        if code == 0:
            self.active_profile = target_profile
            print("✓ Physical microphone device has been completely removed/disabled from the system.")
            return True
        else:
            print(f"Failed to remove microphone: {stderr}", file=sys.stderr)
            return False

    def restore_microphone(self) -> bool:
        """Restores/enables physical mic sources by switching back to a duplex (input+output) profile."""
        if not self.active_profile or not self.card_name:
            return False

        if "input:" in self.active_profile:
            print(f"Microphone is already active. Current profile: {self.active_profile}")
            return True

        # Construct target duplex profile by finding profiles matching the output type with input appended
        # E.g. active is 'output:analog-stereo', look for 'output:analog-stereo+input:analog-stereo'
        target_profile = f"{self.active_profile}+input:analog-stereo"
        
        if target_profile not in self.available_profiles:
            # Search for any valid duplex profile containing our output prefix and input support
            duplex_options = [
                p for p in self.available_profiles 
                if p.startswith(self.active_profile) and "input:" in p
            ]
            if duplex_options:
                target_profile = duplex_options[0]
            else:
                # Find any profile that supports inputs
                any_duplex = [p for p in self.available_profiles if "input:" in p]
                if any_duplex:
                    target_profile = any_duplex[0]
                else:
                    print("Error: Could not locate a hardware profile supporting inputs on this soundcard.", file=sys.stderr)
                    return False

        print(f"Switching card '{self.card_name}' to duplex profile '{target_profile}'...")
        code, _, stderr = self._execute_pactl(["set-card-profile", self.card_name, target_profile])
        if code == 0:
            self.active_profile = target_profile
            print("✓ Physical microphone device has been successfully re-enabled.")
            return True
        else:
            print(f"Failed to restore microphone: {stderr}", file=sys.stderr)
            return False

def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 mic_device_manager.py [status|remove|restore|toggle]")
        sys.exit(1)

    manager = MicDeviceManager()
    action = sys.argv[1].lower()

    if action == "status":
        status = manager.get_status()
        print("\n=== Microphone Hardware Status ===")
        print(f"Soundcard ID:       {status['card_name']}")
        print(f"Active Profile:     {status['active_profile']}")
        print(f"Microphone Removed: {'Yes (Output-Only Mode)' if status['microphone_removed'] else 'No (Duplex Mode)'}")
        print(f"Physical Mic Input: {'Active/Registered' if status['has_physical_input_active'] else 'Inactive/Removed'}")
        print("==================================\n")

    elif action in ("remove", "disable"):
        manager.remove_microphone()

    elif action in ("restore", "enable"):
        manager.restore_microphone()

    elif action == "toggle":
        status = manager.get_status()
        if status["microphone_removed"]:
            manager.restore_microphone()
        else:
            manager.remove_microphone()

    else:
        print(f"Unknown action: {action}. Choose from: status, remove, restore, toggle")
        sys.exit(1)

if __name__ == "__main__":
    main()
