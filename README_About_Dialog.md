# About Dialog - Virtual Oscilloscope

## Overview
The About dialog provides comprehensive information about different parts of the oscilloscope application. It features a tabbed interface with configurable content loaded from text files.

## Features
- **Tabbed Interface**: Organized information in separate tabs
- **Configurable Content**: Information loaded from external text files
- **Professional Design**: Clean, modern interface with proper styling
- **Easy Updates**: Modify content without changing code

## How to Access
1. **Menu Bar**: Help → About (F1)
2. **Keyboard Shortcut**: Press F1

## Dialog Tabs

### 1. Menu Bar Tab
- **Content File**: `about_content/menu_bar.txt`
- **Information**: Details about menu bar functions and shortcuts

### 2. Control Panel Tab
- **Content File**: `about_content/control_panel.txt`
- **Information**: Explanation of knobs, controls, and panels

### 3. Buttons Tab
- **Content File**: `about_content/buttons.txt`
- **Information**: Main control buttons and their keyboard shortcuts

### 4. About Tab
- **Content**: Built-in application information
- **Information**: Version, features, keyboard shortcuts, support

## Updating Content

### To Add New Information:
1. Navigate to the `about_content/` folder
2. Edit the appropriate `.txt` file:
   - `menu_bar.txt` - Menu bar information
   - `control_panel.txt` - Control panel information
   - `buttons.txt` - Button information
3. Save the file
4. Reopen the About dialog to see changes

### Content File Format:
- Plain text format
- Use clear headings and bullet points
- Keep information concise and helpful
- No special formatting required

### Example Content Structure:
```
Section Title

SUBSECTION:
• Point 1 - Description
• Point 2 - Description

ANOTHER SUBSECTION:
• Feature explanation
• Usage instructions
```

## Technical Implementation

### Files Created:
- `about_dialog.py` - Main dialog class
- `about_content/menu_bar.txt` - Menu bar information
- `about_content/control_panel.txt` - Control panel information
- `about_content/buttons.txt` - Button information

### Integration:
- Added Help menu to main application
- F1 keyboard shortcut
- Modal dialog with proper centering
- Automatic content reloading

## Benefits
1. **User-Friendly**: Easy access to help information
2. **Maintainable**: Update content without code changes
3. **Professional**: Clean, organized presentation
4. **Extensible**: Easy to add new tabs or content

## Future Enhancements
- Add more tabs for specific features
- Include images or diagrams
- Add search functionality
- Export help content to PDF

## Usage Tips
- Press F1 anytime for quick help access
- Use tabs to navigate between different topics
- Content is automatically reloaded each time dialog opens
- Close button or Esc key to exit dialog
