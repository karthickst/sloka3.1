# Sanskrit Virtual Keyboard

## Overview
A beautiful, easy-to-use virtual Sanskrit keyboard integrated directly into the Course Content editor. Click characters to type in Devanagari script without needing external keyboard layouts or input tools.

## Features

### 🔤 Complete Devanagari Character Set

#### Vowels (स्वर) - 16 characters
```
अ आ इ ई उ ऊ ऋ ॠ ऌ ॡ ए ऐ ओ औ अं अः
```

#### Consonants (व्यञ्जन) - 36 characters
```
क ख ग घ ङ
च छ ज झ ञ
ट ठ ड ढ ण
त थ द ध न
प फ ब भ म
य र ल व
श ष स ह
क्ष त्र ज्ञ (compound consonants)
```

#### Matras (मात्रा) - 16 diacritical marks
```
ा ि ी ु ू ृ ॄ ॢ ॣ े ै ो ौ ं ः ्
```

#### Numbers (अंक) - 10 digits
```
० १ २ ३ ४ ५ ६ ७ ८ ९
```

#### Symbols (चिह्न) - 4 special symbols
```
। ॥ ॐ ॰
```

## How to Use

### Opening the Keyboard:
1. **Open the Course Editor** (Create or Edit a course)
2. Click the **"🔤 Sanskrit Keyboard"** button above the Course Content editor
3. The virtual keyboard will slide down below the editor

### Typing with the Keyboard:
1. **Click inside** the Course Content editor where you want to type
2. **Click any character** on the virtual keyboard
3. The character is **instantly inserted** at your cursor position
4. Continue clicking to build words and sentences

### Closing the Keyboard:
- Click the **"✕" button** in the keyboard header
- Or click **"🔤 Sanskrit Keyboard"** again to toggle it off
- The keyboard stays hidden until you need it again

## Character Organization

The keyboard is organized into logical sections for easy access:

### 1. **Vowels Section** (स्वर)
- Basic vowels: अ, आ, इ, ई, उ, ऊ
- Vocalic consonants: ऋ, ॠ, ऌ, ॡ
- Diphthongs: ए, ऐ, ओ, औ
- Nasalization: अं, अः

### 2. **Consonants Section** (व्यञ्जन)
- Organized by traditional Sanskrit order
- Grouped by articulation point (वर्ग)
- Includes special compounds: क्ष, त्र, ज्ञ

### 3. **Matras Section** (मात्रा)
- Vowel signs to combine with consonants
- Virama (्) for conjunct consonants
- Anusvara (ं) and Visarga (ः)

### 4. **Numbers Section** (अंक)
- Devanagari numerals 0-9

### 5. **Symbols Section** (चिह्न)
- Sentence markers: । ॥
- Om symbol: ॐ
- Abbreviation mark: ॰

## Examples

### Example 1: Typing "नमस्ते"
1. Click: **न**
2. Click: **म**
3. Click: **स**
4. Click: **्** (virama)
5. Click: **त**
6. Click: **े** (matra)
Result: **नमस्ते**

### Example 2: Typing Gayatri Mantra
```
ॐ भूर्भुवः स्वः
तत्सवितुर्वरेण्यं
भर्गो देवस्य धीमहि
धियो यो नः प्रचोदयात्
```

Click each character in sequence:
- **ॐ** (from Symbols)
- Space (type from keyboard)
- **भ** + **ू** + **र** + **्** + **भ** + **ु** + **व** + **ः**
- And so on...

### Example 3: Numbers
For "१०८" (108):
1. Click: **१**
2. Click: **०**
3. Click: **८**

## Design Features

### 🎨 Beautiful UI
- Clean, modern design
- Color-coded sections
- Smooth animations
- Hover effects on buttons

### 📱 Responsive
- Works on desktop and mobile
- Adjusts button size for smaller screens
- Touch-friendly interface

### ⌨️ User-Friendly
- Clear section labels (English + Sanskrit)
- Large, clickable buttons
- Visual feedback on hover/click
- Easy toggle on/off

### 🚀 Performance
- Instant character insertion
- No page reload needed
- Maintains cursor position
- Works with all Quill editor features

## Technical Implementation

### Character Sets (JavaScript)
```javascript
vowels: ['अ', 'आ', 'इ', 'ई', ...],
consonants: ['क', 'ख', 'ग', 'घ', ...],
matras: ['ा', 'ि', 'ी', 'ु', ...],
numbers: ['०', '१', '२', '३', ...],
symbols: ['।', '॥', 'ॐ', '॰']
```

### Insertion Logic
- Uses Quill's `getSelection()` to find cursor position
- Uses `insertText()` to add character
- Uses `setSelection()` to move cursor after inserted character

### Styling
- Grid layout for organized display
- Devanagari fonts (Noto Sans/Serif Devanagari)
- Purple gradient on hover
- Smooth transitions and animations

## Keyboard Shortcuts

The virtual keyboard **doesn't interfere** with:
- Regular typing (use your physical keyboard normally)
- Quill toolbar buttons
- Copy/paste operations
- Undo/redo (Ctrl+Z / Ctrl+Y)

You can **mix** virtual keyboard clicks with regular typing!

## Tips & Best Practices

### ✅ Do's:
- Use the keyboard for quick character insertion
- Combine with regular keyboard typing
- Use for characters you don't know how to type
- Keep keyboard open while composing Sanskrit text

### 💡 Pro Tips:
1. **For compound consonants**: Click consonant + virama (्) + next consonant
   - Example: क + ् + त = क्त

2. **For matras**: Click consonant first, then matra
   - Example: क + ा = का

3. **Mix with English**: Type English text normally, click for Sanskrit characters

4. **Use symbols**: End verses with । or ॥ for proper punctuation

## Common Sanskrit Words

Try typing these common words:

| Word | Characters to Click |
|------|---------------------|
| नमस्कार | न + म + स + ् + क + ा + र |
| धन्यवाद | ध + न + ् + य + व + ा + द |
| शान्ति | श + ा + न + ् + त + ि |
| योग | य + ो + ग |
| ध्यान | ध + ् + य + ा + न |
| गुरु | ग + ु + र + ु |

## Troubleshooting

**Keyboard not showing?**
- Make sure you're in the Course Editor
- Click the "🔤 Sanskrit Keyboard" button
- Refresh the page if needed

**Characters not inserting?**
- Click inside the Course Content editor first
- Ensure cursor is positioned where you want to type
- Check that the editor is focused (has a blinking cursor)

**Characters look wrong?**
- Install Noto Sans Devanagari font for best display
- Try a different browser (Chrome recommended)
- Check your browser's font rendering settings

**Keyboard covering editor?**
- Scroll up to see the editor
- Close keyboard when not needed (click ✕)
- The editor height is fixed to accommodate the keyboard

## Browser Compatibility

| Browser | Support | Notes |
|---------|---------|-------|
| Chrome  | ✅ Excellent | Recommended |
| Firefox | ✅ Excellent | Full support |
| Safari  | ✅ Good | May need font installation |
| Edge    | ✅ Excellent | Chromium-based |
| Mobile  | ✅ Good | Touch-friendly |

## Fonts

For best display, install these fonts:
- **Noto Sans Devanagari** (included in app)
- **Noto Serif Devanagari** (included in app)

Both fonts are loaded automatically via web fonts.

## Future Enhancements

Potential improvements:
- [ ] Search/filter characters
- [ ] Recently used characters
- [ ] Common word templates
- [ ] Transliteration support (IAST → Devanagari)
- [ ] Keyboard shortcuts for frequent characters
- [ ] Multiple keyboard layouts (Hindi, Marathi, etc.)
- [ ] Export keyboard as standalone widget

## Conclusion

The Sanskrit Virtual Keyboard makes it **incredibly easy** to type in Devanagari without:
- Installing system keyboard layouts
- Memorizing complex key combinations
- Using external input method editors
- Switching between keyboard languages

Just **click and type**! Perfect for slokas, mantras, and Sanskrit educational content. 🙏
