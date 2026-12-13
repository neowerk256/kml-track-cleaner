kml-track-cleaner

A zero-dependency Python script that turns bloated GPS logger KML exports into compact, track-only files with a single command.

Background

For years, I have used hardware GPS loggers to record my trips—starting with a BT747 back in the day and similar devices today. Alongside the actual track, these loggers save a separate point entry for every single recorded waypoint.
When I just want to open a route quickly in Google Earth or a similar viewer, all I need is a slim, clean track. Tools like GPSBabel can do this too, but configuring flags and conversion steps every time felt like too much overhead. This script solves that one itch: pass it a KML file, get a compact -Track.kml file back, and move on.

What It Does

• Removes "My Places" folders and unnecessary <open> tags.
• Drops unused `<Style>` and `<StyleMap>` definitions while keeping styles referenced by the remaining track (including indirect references inside `<StyleMap>`).
• Strips `<IconStyle>` blocks used for waypoint pins.
• Unwraps `<Document>` and `<Folder>` containers when only a single `<Placemark>` remains.
• Saves the output next to the input file with a -Track.kml suffix and prints the exact byte savings.

Usage

Requires Python 3.9+ (uses only the standard library).
```bash
python kml_track_cleaner.py path/to/vacation.kml
```

This creates path/to/vacation-Track.kml in the same directory.
