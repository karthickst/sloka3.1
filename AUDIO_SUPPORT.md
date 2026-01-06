# Audio Format Support & Inline Playback

## Overview
Enhanced audio support with **7 popular audio formats** and **inline playback in popup modal** instead of downloading to local machine.

## Supported Audio Formats

### ✅ Fully Supported Formats

| Format | Extension | MIME Type | Description | Quality |
|--------|-----------|-----------|-------------|---------|
| **MP3** | `.mp3` | `audio/mpeg` | Most common format | Lossy, small size |
| **MP4** | `.mp4` | `audio/mp4` | Modern container | Lossy, good quality |
| **WAV** | `.wav` | `audio/wav` | Uncompressed | Lossless, large size |
| **M4A** | `.m4a` | `audio/mp4` | Apple audio | Lossy, good quality |
| **OGG** | `.ogg` | `audio/ogg` | Open source | Lossy, good compression |
| **AAC** | `.aac` | `audio/aac` | Advanced audio | Lossy, excellent quality |
| **FLAC** | `.flac` | `audio/flac` | Free lossless | Lossless, medium size |

## Features

### 🎵 Inline Audio Player
- ✅ **Popup Modal** - Audio plays in beautiful modal overlay
- ✅ **No Downloads** - Files stream directly, not downloaded
- ✅ **HTML5 Player** - Standard browser controls (play, pause, volume, seek)
- ✅ **Responsive** - Works on desktop and mobile
- ✅ **Quick Access** - One click to play

### 🔒 Security
- ✅ **Access Control** - Only authorized users can play audio
- ✅ **Session Validation** - Server verifies user permissions
- ✅ **Proxy Streaming** - Files served through secure backend proxy
- ✅ **No Direct URLs** - Blob storage URLs protected

### 📱 User Experience
- ✅ **Instant Playback** - Click audio file to play immediately
- ✅ **File Information** - Displays filename in modal
- ✅ **Easy Close** - Click X or Close button to dismiss
- ✅ **Auto-pause** - Stops playback when modal closes

## How It Works

### For Users (Viewing Course):

1. **Open a course** with audio files
2. **Click on any audio file** (marked with 🎵 icon)
3. **Audio player modal opens** with the file loaded
4. **Player controls appear** - play, pause, seek, volume
5. **Audio streams inline** - no download to your computer
6. **Click X or Close** to stop playback and close modal

### For Admins (Uploading Audio):

1. **Create or edit a course**
2. **Click "Select File"** in the file upload section
3. **Choose audio file** (mp3, mp4, wav, m4a, ogg, aac, flac)
4. **Select "Audio" type** from dropdown
5. **Optional: Add description**
6. **Click "Add File"** to upload
7. **Audio uploads to Vercel Blob Storage**
8. **File appears in course with 🎵 icon**

## Technical Implementation

### Backend Changes

#### Allowed Extensions (config.py)
```python
ALLOWED_EXTENSIONS = {
    'txt', 'pdf', 'doc', 'docx',  # Documents
    'png', 'jpg', 'jpeg', 'gif',  # Images
    'mp3', 'mp4', 'wav', 'm4a', 'ogg', 'aac', 'flac',  # Audio
    'zip'  # Archives
}
```

#### MIME Type Detection (app.py)
```python
if filename.endswith('.mp3'): mimetype = 'audio/mpeg'
elif filename.endswith('.mp4'): mimetype = 'audio/mp4'
elif filename.endswith('.wav'): mimetype = 'audio/wav'
elif filename.endswith('.ogg'): mimetype = 'audio/ogg'
elif filename.endswith('.m4a'): mimetype = 'audio/mp4'
elif filename.endswith('.aac'): mimetype = 'audio/aac'
elif filename.endswith('.flac'): mimetype = 'audio/flac'
```

#### Inline Content Disposition
```python
# Files served with inline disposition (not attachment)
headers={
    'Content-Disposition': 'inline',
    'Cache-Control': 'public, max-age=31536000'
}
```

### Frontend Changes

#### Audio Player Modal (index.html)
```html
<div id="audio-player-modal" class="modal-overlay">
    <div class="modal-content">
        <h2 id="audio-player-title">Audio Player</h2>
        <audio id="audio-player" controls>
            <source id="audio-source" src="" type="">
        </audio>
    </div>
</div>
```

#### File Type Detection (app-jquery.js)
```javascript
const AudioPlayer = {
    open: function(fileId, filename) {
        const fileExt = filename.toLowerCase().split('.').pop();
        let mimeType = 'audio/mpeg'; // default

        if (fileExt === 'mp3') mimeType = 'audio/mpeg';
        else if (fileExt === 'mp4') mimeType = 'audio/mp4';
        // ... other formats
    }
};
```

## Audio Player Features

### Controls Available:
- ▶️ **Play/Pause** button
- ⏩ **Seek bar** - Jump to any position
- 🔊 **Volume control** - Adjust or mute
- ⏱️ **Time display** - Current time / Total duration
- ⬇️ **Download** option (if enabled)

### Browser Support:

| Browser | MP3 | MP4/M4A | WAV | OGG | AAC | FLAC |
|---------|-----|---------|-----|-----|-----|------|
| Chrome  | ✅  | ✅      | ✅  | ✅  | ✅  | ✅   |
| Firefox | ✅  | ✅      | ✅  | ✅  | ✅  | ✅   |
| Safari  | ✅  | ✅      | ✅  | ❌  | ✅  | ❌   |
| Edge    | ✅  | ✅      | ✅  | ✅  | ✅  | ✅   |

*Note: OGG and FLAC may not work in Safari due to codec limitations*

## File Size Recommendations

### For Best Performance:

| Use Case | Recommended Format | Max Size | Notes |
|----------|-------------------|----------|-------|
| **Slokas/Mantras** | MP3 (128kbps) | 5 MB | Good quality, small |
| **Music Lessons** | AAC (192kbps) | 10 MB | Better quality |
| **High Quality** | FLAC | 50 MB | Lossless, large |
| **Voice Only** | MP3 (64kbps) | 3 MB | Speech optimized |
| **Master Quality** | WAV | 100 MB | Studio quality |

### Current Upload Limit:
- **Maximum file size**: 16 MB (configurable in .env)
- Increase limit by setting `MAX_CONTENT_LENGTH` environment variable

## Example Use Cases

### 1. Sanskrit Sloka Recitation
- **Format**: MP3 (128kbps)
- **Size**: ~1-2 MB per sloka
- **Duration**: 1-2 minutes
- **Perfect for**: Clear pronunciation, easy listening

### 2. Mantra Chanting
- **Format**: AAC (192kbps)
- **Size**: ~3-5 MB
- **Duration**: 3-5 minutes
- **Perfect for**: Meditation, practice

### 3. Classical Music Lesson
- **Format**: FLAC or AAC
- **Size**: ~20-30 MB
- **Duration**: 10-15 minutes
- **Perfect for**: Music students, detailed listening

### 4. Lecture/Teaching
- **Format**: MP3 (96kbps)
- **Size**: ~5-10 MB
- **Duration**: 30-60 minutes
- **Perfect for**: Voice content, lectures

## Troubleshooting

### Audio Not Playing?

**Check Format Compatibility:**
- Use MP3 or MP4 for maximum compatibility
- Avoid OGG/FLAC if targeting Safari users

**File Size Issues:**
- Ensure file is under 16 MB
- Compress large files before uploading
- Use lower bitrate for longer recordings

**Browser Issues:**
- Try different browser (Chrome recommended)
- Check browser audio permissions
- Update browser to latest version

### Audio Downloads Instead of Playing?

**This should NOT happen** - if it does:
1. Clear browser cache
2. Check Content-Disposition headers
3. Verify file_type is set to "audio" in database
4. Check JavaScript console for errors

### Poor Audio Quality?

**Optimize Your Files:**
- Use 128kbps for voice (slokas, mantras)
- Use 192kbps for music
- Use 256kbps or higher for high quality
- Consider FLAC for archival/master recordings

## Converting Audio Files

### Recommended Tools:

**Free Online:**
- CloudConvert (cloudconvert.com)
- Online Audio Converter (online-audio-converter.com)
- Convertio (convertio.co/audio-converter)

**Desktop Software:**
- Audacity (free, open source)
- FFmpeg (command line, advanced)
- iTunes/Music app (Mac)

### Conversion Examples:

**Using Audacity:**
1. File → Open (select your audio)
2. File → Export → Export as MP3
3. Choose quality (128-192 kbps recommended)
4. Save and upload

**Using FFmpeg:**
```bash
# Convert to MP3 (128kbps)
ffmpeg -i input.wav -b:a 128k output.mp3

# Convert to AAC (192kbps)
ffmpeg -i input.wav -c:a aac -b:a 192k output.m4a

# Convert to FLAC (lossless)
ffmpeg -i input.wav output.flac
```

## Best Practices

### ✅ Do's:
- Use MP3 or AAC for maximum compatibility
- Compress files to reduce size
- Add descriptive filenames
- Test audio before uploading
- Use appropriate bitrate for content type

### ❌ Don'ts:
- Upload extremely large files (>50 MB)
- Use obscure audio formats
- Upload copyrighted content without permission
- Forget to test playback on different devices

## API Endpoints

### Get File URL
```
GET /api/files/{file_id}/url
Returns: { "url": "/api/files/{file_id}/view" }
```

### View/Play File (Inline)
```
GET /api/files/{file_id}/view
Returns: Audio stream with inline disposition
Headers:
  Content-Disposition: inline
  Cache-Control: public, max-age=31536000
```

### Download File
```
GET /api/files/{file_id}/download
Returns: Audio file as attachment (for download)
```

## Security Considerations

### Access Control:
- ✅ Login required to view/play audio
- ✅ Students can only access assigned courses
- ✅ Admins can access all audio files
- ✅ Session validation on every request

### File Storage:
- ✅ Files stored in Vercel Blob Storage
- ✅ URLs are proxied through backend
- ✅ Direct blob URLs not exposed to frontend
- ✅ Automatic cleanup when files deleted

## Future Enhancements

Potential improvements:
- [ ] Playlist support (multiple tracks)
- [ ] Playback speed control (0.5x - 2x)
- [ ] Loop/repeat functionality
- [ ] Keyboard shortcuts (space to play/pause)
- [ ] Waveform visualization
- [ ] Audio transcription/subtitles
- [ ] Download option for offline listening
- [ ] Background playback

## Conclusion

Audio files now:
- ✅ Support 7 popular formats (MP3, MP4, WAV, M4A, OGG, AAC, FLAC)
- ✅ Play inline in beautiful modal popup
- ✅ Stream without downloading to local machine
- ✅ Work on all modern browsers
- ✅ Provide excellent user experience

Perfect for Sanskrit slokas, mantras, music lessons, and educational content! 🎵
