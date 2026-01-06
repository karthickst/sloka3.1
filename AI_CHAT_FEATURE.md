# AI Sanskrit Learning Assistant

## Overview
An interactive AI-powered chat feature that helps students learn Sanskrit by translating English words to Sanskrit (Devanagari script) with **text-to-speech pronunciation**.

## Features

### 🤖 AI Translation
- **English to Sanskrit** translation
- Supports both OpenAI API (premium) and dictionary-based (free) translation
- Instant responses with beautiful chat interface
- Conversation history maintained during session

### 🔊 Text-to-Speech Pronunciation
- **One-click pronunciation** of Sanskrit words
- Uses browser's Web Speech API (no external dependencies)
- Hindi locale for accurate Devanagari pronunciation
- Visual feedback while playing
- Slower speech rate (0.8x) for clarity

### 💬 Chat Interface
- **Beautiful gradient design** with modern UI
- User messages in purple bubbles (right-aligned)
- AI responses in white bubbles (left-aligned)
- **Large Sanskrit text display** with special highlighting
- Timestamps for each message
- Auto-scroll to latest message
- Loading animation while translating

### 📚 Built-in Dictionary
30+ common Sanskrit words including:
- Greetings: hello (नमस्ते), welcome (स्वागतम्)
- Emotions: love (प्रेम), peace (शान्ति), joy (आनन्द)
- Spiritual: om (ॐ), meditation (ध्यान), yoga (योग)
- Nature: sun (सूर्य), moon (चन्द्र), water (जल), fire (अग्नि)
- Family: mother (माता), father (पिता)
- Concepts: knowledge (ज्ञान), wisdom (प्रज्ञा), truth (सत्य)

## How to Use

### For Students:

1. **Login** as a student
2. **Click "🤖 Sanskrit AI Chat"** button (top right)
3. **Chat panel opens** with welcome message
4. **Type English word** (e.g., "hello", "peace", "love")
5. **Press Enter** or click "Send"
6. **View Sanskrit translation** in large Devanagari text
7. **Click "🔊 Pronounce"** to hear the word
8. **Type more words** to continue learning!

### Example Conversation:

**You:** hello
**AI:**
- English: hello
- Sanskrit: **नमस्ते**
- [🔊 Pronounce button]

**You:** peace
**AI:**
- English: peace
- Sanskrit: **शान्ति**
- [🔊 Pronounce button]

## Translation Modes

### Mode 1: OpenAI API (Premium)
**When configured:**
- Uses GPT-3.5-turbo for translation
- Handles any English word or phrase
- Provides accurate translations
- Can transliterate proper nouns

**Setup:**
1. Get OpenAI API key from platform.openai.com
2. Add to `.env` file:
   ```
   OPENAI_API_KEY=sk-your-key-here
   ```
3. Restart server

### Mode 2: Dictionary (Free, Default)
**When OpenAI not configured:**
- Uses built-in 30+ word dictionary
- Perfect for common Sanskrit terms
- Instant responses (no API calls)
- No API costs

**If word not found:**
- Shows helpful message
- Suggests trying common words
- Still displays in proper chat format

## Technical Implementation

### Frontend (JavaScript)

**AIChat Module:**
```javascript
AIChat.init()              // Initialize chat
AIChat.toggle()            // Show/hide chat panel
AIChat.sendMessage()       // Send translation request
AIChat.pronounce(text)     // Speak Sanskrit text
AIChat.addAIMessage()      // Display translation
```

**Text-to-Speech:**
```javascript
const utterance = new SpeechSynthesisUtterance(text);
utterance.lang = 'hi-IN';  // Hindi locale for Devanagari
utterance.rate = 0.8;      // Slower for clarity
window.speechSynthesis.speak(utterance);
```

### Backend (Python/Flask)

**Translation Endpoint:**
```python
POST /api/ai/translate
{
    "text": "hello"
}

Response:
{
    "sanskrit": "नमस्ते",
    "english": "hello",
    "method": "dictionary"  // or "openai"
}
```

**Dictionary-based Translation:**
```python
dictionary = {
    'hello': 'नमस्ते',
    'peace': 'शान्ति',
    'love': 'प्रेम',
    # ... 30+ words
}
```

**OpenAI Translation:**
```python
response = openai.ChatCompletion.create(
    model="gpt-3.5-turbo",
    messages=[
        {
            "role": "system",
            "content": "You are a Sanskrit language expert..."
        },
        {
            "role": "user",
            "content": f"Translate to Sanskrit: {english_text}"
        }
    ]
)
```

## UI Components

### Chat Panel
- **Header**: Gradient purple background with title and close button
- **Messages Area**: Scrollable 400px height, light gray background
- **Input Area**: Flexible text input with send button
- **Tip Text**: Helpful hint below input

### Message Styles
- **User bubbles**: Purple gradient, white text, right-aligned
- **AI bubbles**: White with border, left-aligned
- **Sanskrit text**: Large (24px), yellow highlight, orange left border
- **Pronounce button**: Orange gradient, white text, hover animations

### Animations
- **Panel slide down**: Smooth 300ms animation
- **Messages fade in**: Messages appear with fade + slide up
- **Button hover**: Lift effect on hover
- **Playing state**: Pulse animation while speaking

## Browser Compatibility

| Feature | Chrome | Firefox | Safari | Edge |
|---------|--------|---------|--------|------|
| Chat Interface | ✅ | ✅ | ✅ | ✅ |
| Translation | ✅ | ✅ | ✅ | ✅ |
| Text-to-Speech | ✅ | ✅ | ✅ | ✅ |
| Devanagari Display | ✅ | ✅ | ✅ | ✅ |

**Note:** Text-to-speech uses browser's built-in voices. Quality may vary by OS/browser.

## Security

### Access Control
- ✅ **Login required** - Only authenticated users
- ✅ **Session validation** - Server checks auth on each request
- ✅ **Rate limiting recommended** - Consider adding for production

### API Key Protection
- ✅ **Environment variables** - API keys in .env file
- ✅ **Server-side only** - Never exposed to frontend
- ✅ **Fallback mode** - Works without API key

## Cost Considerations

### Dictionary Mode (Free)
- **Cost**: $0
- **Limitations**: Only 30+ predefined words
- **Speed**: Instant
- **Best for**: Learning common Sanskrit terms

### OpenAI API Mode
- **Cost**: ~$0.002 per 1000 tokens (~$0.0001 per translation)
- **Limitations**: API rate limits
- **Speed**: ~1-2 seconds
- **Best for**: Advanced translations, any word/phrase

**Example usage cost:**
- 1,000 translations ≈ $0.10
- 10,000 translations ≈ $1.00

## Admin Dictionary Management

### NEW FEATURE: Database-Backed Dictionary

Admins can now manage the Sanskrit dictionary through a beautiful UI interface, without editing code!

**How to Access:**
1. Login as admin
2. Click **"📚 Manage Dictionary"** button (top navigation)
3. Dictionary management modal opens

**Features:**
- ✅ **Add New Words** - Contribute Sanskrit translations to help students
- ✅ **Search Dictionary** - Find words instantly with live search
- ✅ **Filter by Category** - Organize by adjective, noun, verb, spiritual, education, etc.
- ✅ **Update Entries** - Edit transliteration, meaning, or category
- ✅ **Delete Entries** - Remove incorrect or duplicate words
- ✅ **Database Storage** - All words saved permanently in PostgreSQL
- ✅ **User Tracking** - Know who added each word

**Add Word Form Fields:**
1. **English Word** (required) - The English word to translate
2. **Sanskrit Word** (required) - Devanagari script translation
3. **Transliteration** (optional) - Romanized pronunciation (IAST)
4. **Meaning** (optional) - Detailed explanation or context
5. **Category** (optional) - Tag for organization (spiritual, greeting, emotion, etc.)

**Example Entry:**
```
English Word: knowledge
Sanskrit Word: ज्ञान
Transliteration: jñāna
Meaning: deep understanding, wisdom acquired through study
Category: spiritual
```

**Dictionary Priority:**
When a student translates a word, the system checks in this order:
1. **Database dictionary** (admin-managed) ✅ FIRST
2. **Built-in dictionary** (30+ hardcoded words)
3. **OpenAI API** (if configured)
4. **Not found message**

### Extending the Dictionary (Old Method)

You can still add words by editing `backend/app.py` if needed:

```python
dictionary = {
    # ... existing words ...
    'your_word': 'संस्कृत_translation',
    'another_word': 'अन्य_शब्द',
}
```

However, **using the admin UI is recommended** for easier management!

### Recommended Additions:
- **Numbers**: one (एक), two (द्वि), three (त्रि)
- **Colors**: red (रक्त), blue (नील), white (श्वेत)
- **Actions**: speak (वद), read (पठ), write (लिख)
- **Common phrases**: good morning, good night, how are you

## Troubleshooting

### Chat not appearing?
- Ensure you're logged in as a student
- Check JavaScript console for errors
- Try refreshing the page

### Translation not working?
- Check server logs for errors
- Verify internet connection (for OpenAI mode)
- Try dictionary words: hello, peace, love

### Pronunciation not playing?
- Check browser supports Web Speech API
- Verify system volume is on
- Try Chrome/Firefox (best support)
- Check browser permissions for audio

### Words not found?
- Try common words from the welcome message
- Check spelling (lowercase)
- Consider adding to dictionary or using OpenAI mode

## Usage Examples

### Learning Scenario 1: Greetings
```
Student: hello
AI: नमस्ते [Pronounce]

Student: thank you
AI: धन्यवाद [Pronounce]

Student: welcome
AI: स्वागतम् [Pronounce]
```

### Learning Scenario 2: Spiritual Terms
```
Student: om
AI: ॐ [Pronounce]

Student: meditation
AI: ध्यान [Pronounce]

Student: yoga
AI: योग [Pronounce]

Student: peace
AI: शान्ति [Pronounce]
```

### Learning Scenario 3: Nature
```
Student: sun
AI: सूर्य [Pronounce]

Student: moon
AI: चन्द्र [Pronounce]

Student: water
AI: जल [Pronounce]

Student: fire
AI: अग्नि [Pronounce]
```

## Future Enhancements

Potential improvements:
- [ ] **Conversation history** saved to database
- [ ] **Favorite words** list for each student
- [ ] **Pronunciation scoring** - compare student vs AI
- [ ] **Voice input** - speak English, get Sanskrit
- [ ] **Word of the day** feature
- [ ] **Quiz mode** - test knowledge
- [ ] **Transliteration** - IAST romanization
- [ ] **Sentence translation** - beyond single words
- [ ] **Context examples** - how to use the word
- [ ] **Etymology** - word origin and meaning

## Files Modified

1. **frontend/index.html** - Added chat panel UI and dictionary management modal
2. **frontend/static/css/styles.css** - Added chat and dictionary styling
3. **frontend/static/js/app-jquery.js** - Added AIChat and DictionaryManager modules
4. **backend/app.py** - Added translation and dictionary CRUD endpoints
5. **backend/database.py** - Added sanskrit_dictionary table
6. **AI_CHAT_FEATURE.md** - This documentation

## Database Schema

### sanskrit_dictionary Table
```sql
CREATE TABLE sanskrit_dictionary (
    id SERIAL PRIMARY KEY,
    english_word VARCHAR(255) UNIQUE NOT NULL,
    sanskrit_word VARCHAR(255) NOT NULL,
    transliteration VARCHAR(255),
    meaning TEXT,
    category VARCHAR(100),
    added_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (added_by) REFERENCES users(id) ON DELETE SET NULL
)
```

**Indexes:**
- `idx_dict_english` - Fast lookups by English word
- `idx_dict_category` - Fast filtering by category

## API Reference

### POST /api/ai/translate
Translate English text to Sanskrit

**Request:**
```json
{
    "text": "hello"
}
```

**Response (Success - Database):**
```json
{
    "sanskrit": "नमस्ते",
    "english": "hello",
    "method": "database_dictionary"
}
```

**Response (Success - Built-in):**
```json
{
    "sanskrit": "नमस्ते",
    "english": "hello",
    "method": "dictionary"
}
```

**Response (Success - OpenAI):**
```json
{
    "sanskrit": "नमस्ते",
    "english": "hello",
    "method": "openai"
}
```

**Response (Not Found):**
```json
{
    "sanskrit": "शब्द नहीं मिला",
    "english": "unknownword",
    "method": "not_found",
    "message": "The word 'unknownword' is not in our dictionary yet..."
}
```

**Response (Error):**
```json
{
    "error": "Translation failed"
}
```

### GET /api/dictionary
Get all dictionary entries (admin only)

**Query Parameters:**
- `search` (optional) - Search in English or Sanskrit words
- `category` (optional) - Filter by category

**Response:**
```json
{
    "entries": [
        {
            "id": 1,
            "english_word": "knowledge",
            "sanskrit_word": "ज्ञान",
            "transliteration": "jñāna",
            "meaning": "deep understanding",
            "category": "spiritual",
            "added_by": 1,
            "added_by_email": "admin@saikalpataru.com",
            "created_at": "2026-01-05T20:00:00Z",
            "updated_at": "2026-01-05T20:00:00Z"
        }
    ]
}
```

### POST /api/dictionary
Add new dictionary entry (admin only)

**Request:**
```json
{
    "english_word": "knowledge",
    "sanskrit_word": "ज्ञान",
    "transliteration": "jñāna",
    "meaning": "deep understanding",
    "category": "spiritual"
}
```

**Response (Success):**
```json
{
    "id": 1,
    "message": "Dictionary entry added successfully"
}
```

**Response (Duplicate):**
```json
{
    "error": "This English word already exists in the dictionary"
}
```

### PUT /api/dictionary/:id
Update dictionary entry (admin only)

**Request:**
```json
{
    "english_word": "knowledge",
    "sanskrit_word": "ज्ञान",
    "transliteration": "jñāna",
    "meaning": "enhanced meaning here",
    "category": "spiritual"
}
```

**Response:**
```json
{
    "message": "Dictionary entry updated successfully"
}
```

### DELETE /api/dictionary/:id
Delete dictionary entry (admin only)

**Response:**
```json
{
    "message": "Dictionary entry deleted successfully"
}
```

### GET /api/dictionary/categories
Get all available categories (admin only)

**Response:**
```json
{
    "categories": [
        "spiritual",
        "greeting",
        "emotion",
        "education",
        "adjective"
    ]
}
```

## Keyboard Shortcuts

- **Enter** - Send message
- **Esc** - Close chat panel (future feature)

## Best Practices

### For Students:
- Start with common words from the welcome message
- Click pronounce to learn correct pronunciation
- Type one word at a time for best results
- Practice pronunciation by repeating after AI

### For Administrators:
- Monitor API usage if using OpenAI
- Add frequently requested words to dictionary
- Consider setting up OpenAI API for better experience
- Keep dictionary updated with relevant terms

## Conclusion

The AI Sanskrit Learning Assistant provides an interactive, engaging way for students to:
- ✅ Learn Sanskrit vocabulary
- ✅ Hear correct pronunciation
- ✅ Practice at their own pace
- ✅ Get instant feedback

Perfect for beginners learning Sanskrit slokas, mantras, and basic vocabulary! 🙏
