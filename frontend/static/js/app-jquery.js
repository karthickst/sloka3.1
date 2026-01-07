// Student Course Management System - jQuery Implementation
// Modern, clean jQuery code with best practices

(function($) {
    'use strict';

    // ==================== Configuration ====================
    const API_BASE = '/api';

    // ==================== State Management ====================
    const AppState = {
        currentUser: null,
        currentView: 'login',
        courses: [],
        students: [],
        quillEditor: null,
        lyricsEditor: null,
        audioEditor: null,
        courseContentEditor: null,  // Rich text editor for course content
        editingCourse: null,
        viewingCourse: null,
        assigningCourse: null,
        courseFiles: [],  // Track files for current course being edited
        sanskritKeyboardVisible: false
    };

    // ==================== Feature Settings Management ====================
    const FeatureSettings = {
        features: {},

        async load() {
            try {
                const response = await $.ajax({
                    url: '/api/settings/features',
                    method: 'GET'
                });
                this.features = response.features || {};
                return this.features;
            } catch (error) {
                console.error('Failed to load feature settings:', error);
                return {};
            }
        },

        isEnabled(featureName) {
            return this.features[featureName] === true;
        },

        async toggle(featureName, enabled) {
            try {
                const response = await $.ajax({
                    url: `/api/settings/features/${featureName}`,
                    method: 'PUT',
                    contentType: 'application/json',
                    data: JSON.stringify({ enabled })
                });
                this.features[featureName] = enabled;
                return response;
            } catch (error) {
                console.error('Failed to toggle feature:', error);
                throw error;
            }
        }
    };

    // ==================== Utility Functions ====================
    function showToast(message, type = 'success') {
        const $toast = $('<div class="message-toast"></div>')
            .addClass(type)
            .text(message);

        $('body').append($toast);

        setTimeout(() => {
            $toast.fadeOut(300, function() {
                $(this).remove();
            });
        }, 3000);
    }

    function updateAIChatStatusUI(enabled) {
        const icon = enabled ? '🤖' : '🔒';
        const text = enabled ? 'AI Chat: Enabled' : 'AI Chat: Disabled';
        const btnClass = enabled ? 'btn-success' : 'btn-warning';

        $('#ai-chat-status-icon').text(icon);
        $('#ai-chat-status-text').text(text);
        $('#toggle-ai-chat-feature-btn')
            .removeClass('btn-secondary btn-success btn-warning')
            .addClass(btnClass);
    }

    // ==================== Sanskrit Keyboard ====================
    const SanskritKeyboard = {
        // Devanagari character sets
        vowels: ['अ', 'आ', 'इ', 'ई', 'उ', 'ऊ', 'ऋ', 'ॠ', 'ऌ', 'ॡ', 'ए', 'ऐ', 'ओ', 'औ', 'अं', 'अः'],
        consonants: [
            'क', 'ख', 'ग', 'घ', 'ङ',
            'च', 'छ', 'ज', 'झ', 'ञ',
            'ट', 'ठ', 'ड', 'ढ', 'ण',
            'त', 'थ', 'द', 'ध', 'न',
            'प', 'फ', 'ब', 'भ', 'म',
            'य', 'र', 'ल', 'व',
            'श', 'ष', 'स', 'ह',
            'क्ष', 'त्र', 'ज्ञ'
        ],
        matras: ['ा', 'ि', 'ी', 'ु', 'ू', 'ृ', 'ॄ', 'ॢ', 'ॣ', 'े', 'ै', 'ो', 'ौ', 'ं', 'ः', '्'],
        numbers: ['०', '१', '२', '३', '४', '५', '६', '७', '८', '९'],
        symbols: ['।', '॥', 'ॐ', '॰'],

        init: function() {
            this.renderKeyboard();
            this.attachEventHandlers();
        },

        renderKeyboard: function() {
            const $container = $('#sanskrit-chars');
            $container.empty();

            // Create sections
            this.createSection($container, 'Vowels (स्वर)', this.vowels);
            this.createSection($container, 'Consonants (व्यञ्जन)', this.consonants);
            this.createSection($container, 'Matras (मात्रा)', this.matras);
            this.createSection($container, 'Numbers (अंक)', this.numbers);
            this.createSection($container, 'Symbols (चिह्न)', this.symbols);
        },

        createSection: function($container, title, chars) {
            const $section = $('<div class="keyboard-section"></div>');
            $section.append(`<div class="keyboard-section-title">${title}</div>`);

            const $grid = $('<div class="keyboard-char-grid"></div>');
            chars.forEach(char => {
                const $btn = $(`<button type="button" class="sanskrit-char-btn">${char}</button>`);
                $btn.on('click', () => this.insertChar(char));
                $grid.append($btn);
            });

            $section.append($grid);
            $container.append($section);
        },

        insertChar: function(char) {
            if (AppState.courseContentEditor) {
                const range = AppState.courseContentEditor.getSelection(true);
                AppState.courseContentEditor.insertText(range.index, char);
                AppState.courseContentEditor.setSelection(range.index + 1);
            }
        },

        toggle: function() {
            AppState.sanskritKeyboardVisible = !AppState.sanskritKeyboardVisible;
            if (AppState.sanskritKeyboardVisible) {
                $('#sanskrit-keyboard').slideDown(200);
            } else {
                $('#sanskrit-keyboard').slideUp(200);
            }
        },

        hide: function() {
            AppState.sanskritKeyboardVisible = false;
            $('#sanskrit-keyboard').slideUp(200);
        },

        attachEventHandlers: function() {
            $('#toggle-sanskrit-keyboard').on('click', (e) => {
                e.preventDefault();
                this.toggle();
            });

            $('#close-sanskrit-keyboard').on('click', (e) => {
                e.preventDefault();
                this.hide();
            });
        }
    };

    // ==================== AI Chat Module ====================
    const AIChat = {
        isOpen: false,
        currentUtterance: null,

        init: function() {
            this.attachEventHandlers();
            this.displayWelcomeMessage();
        },

        attachEventHandlers: function() {
            $('#toggle-ai-chat-btn').on('click', () => this.toggle());
            $('#close-ai-chat').on('click', () => this.hide());
            $('#send-chat-btn').on('click', () => this.sendMessage());

            $('#chat-input').on('keypress', (e) => {
                if (e.which === 13) { // Enter key
                    e.preventDefault();
                    this.sendMessage();
                }
            });
        },

        toggle: function() {
            this.isOpen = !this.isOpen;
            if (this.isOpen) {
                $('#ai-chat-panel').slideDown(300);
                $('#chat-input').focus();
            } else {
                $('#ai-chat-panel').slideUp(300);
            }
        },

        hide: function() {
            this.isOpen = false;
            $('#ai-chat-panel').slideUp(300);
        },

        displayWelcomeMessage: function() {
            const welcomeHtml = `
                <div class="chat-message chat-message-ai">
                    <div class="chat-bubble chat-bubble-ai">
                        <strong>🙏 Welcome to Sanskrit Learning Assistant!</strong><br><br>
                        I can help you translate English words to Sanskrit and pronounce them.<br><br>
                        Try typing words like: <em>hello, peace, love, knowledge, wisdom</em>
                    </div>
                    <div class="chat-timestamp">${this.getTimestamp()}</div>
                </div>
            `;
            $('#chat-messages').html(welcomeHtml);
        },

        addUserMessage: function(text) {
            const messageHtml = `
                <div class="chat-message chat-message-user">
                    <div class="chat-bubble chat-bubble-user">
                        ${this.escapeHtml(text)}
                    </div>
                    <div class="chat-timestamp">${this.getTimestamp()}</div>
                </div>
            `;
            $('#chat-messages').append(messageHtml);
            this.scrollToBottom();
        },

        addAIMessage: function(sanskrit, english, message = null) {
            const messageId = 'msg-' + Date.now();
            let messageHtml = `
                <div class="chat-message chat-message-ai">
                    <div class="chat-bubble chat-bubble-ai">
                        <strong>English:</strong> ${this.escapeHtml(english)}<br>
                        <div class="sanskrit-text">${this.escapeHtml(sanskrit)}</div>
                        <button class="pronunciation-btn" data-text="${this.escapeHtml(sanskrit)}" data-msg-id="${messageId}">
                            🔊 Pronounce
                        </button>
            `;

            if (message) {
                messageHtml += `<br><br><small style="color: #666;">${this.escapeHtml(message)}</small>`;
            }

            messageHtml += `
                    </div>
                    <div class="chat-timestamp">${this.getTimestamp()}</div>
                </div>
            `;

            $('#chat-messages').append(messageHtml);
            this.scrollToBottom();

            // Attach pronunciation handler
            $(`[data-msg-id="${messageId}"]`).on('click', function() {
                const text = $(this).data('text');
                AIChat.pronounce(text, $(this));
            });
        },

        addLoadingMessage: function() {
            const loadingHtml = `
                <div class="chat-message chat-message-ai" id="loading-message">
                    <div class="chat-loading">Translating</div>
                </div>
            `;
            $('#chat-messages').append(loadingHtml);
            this.scrollToBottom();
        },

        removeLoadingMessage: function() {
            $('#loading-message').remove();
        },

        sendMessage: function() {
            const text = $('#chat-input').val().trim();

            if (!text) return;

            // Add user message
            this.addUserMessage(text);

            // Clear input
            $('#chat-input').val('');

            // Show loading
            this.addLoadingMessage();

            // Send to API
            $.ajax({
                url: `${API_BASE}/ai/translate`,
                method: 'POST',
                contentType: 'application/json',
                data: JSON.stringify({ text: text }),
                success: (response) => {
                    this.removeLoadingMessage();
                    this.addAIMessage(
                        response.sanskrit,
                        response.english,
                        response.message
                    );
                },
                error: (xhr) => {
                    this.removeLoadingMessage();
                    const error = xhr.responseJSON?.error || 'Translation failed';
                    this.addAIMessage(
                        '❌',
                        text,
                        `Error: ${error}. Please try again.`
                    );
                }
            });
        },

        pronounce: function(text, $button) {
            // Stop any ongoing speech
            if (this.currentUtterance) {
                window.speechSynthesis.cancel();
            }

            // Check if browser supports speech synthesis
            if (!('speechSynthesis' in window)) {
                alert('Sorry, your browser does not support text-to-speech.');
                return;
            }

            // Create utterance
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'hi-IN'; // Hindi locale (closest to Sanskrit)
            utterance.rate = 0.8; // Slower for clarity
            utterance.pitch = 1.0;

            // Visual feedback
            $button.addClass('playing').html('🔊 Playing...');

            // Event handlers
            utterance.onend = () => {
                $button.removeClass('playing').html('🔊 Pronounce');
                this.currentUtterance = null;
            };

            utterance.onerror = () => {
                $button.removeClass('playing').html('🔊 Pronounce');
                this.currentUtterance = null;
                alert('Pronunciation failed. Please try again.');
            };

            // Speak
            this.currentUtterance = utterance;
            window.speechSynthesis.speak(utterance);
        },

        scrollToBottom: function() {
            const $messages = $('#chat-messages');
            $messages.scrollTop($messages[0].scrollHeight);
        },

        getTimestamp: function() {
            const now = new Date();
            return now.toLocaleTimeString('en-US', {
                hour: 'numeric',
                minute: '2-digit',
                hour12: true
            });
        },

        escapeHtml: function(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
    };

    // ==================== Dictionary Manager Module ====================
    const DictionaryManager = {
        init: function() {
            this.attachEventHandlers();
        },

        attachEventHandlers: function() {
            $('#manage-dictionary-btn').on('click', () => this.open());
            $('#close-dictionary-modal, #close-dictionary-btn').on('click', () => this.close());
            $('#add-word-form').on('submit', (e) => {
                e.preventDefault();
                this.addWord();
            });
            $('#cancel-add-word').on('click', () => this.clearForm());
            $('#dict-search-btn').on('click', () => this.loadEntries());
            $('#dict-search').on('keypress', (e) => {
                if (e.which === 13) {
                    e.preventDefault();
                    this.loadEntries();
                }
            });
            $('#dict-filter-category').on('change', () => this.loadEntries());
        },

        open: function() {
            $('#dictionary-modal').fadeIn(300);
            this.loadEntries();
        },

        close: function() {
            $('#dictionary-modal').fadeOut(300);
            this.clearForm();
        },

        clearForm: function() {
            $('#add-word-form')[0].reset();
        },

        loadEntries: function() {
            const search = $('#dict-search').val().trim();
            const category = $('#dict-filter-category').val();

            let url = `${API_BASE}/dictionary?`;
            if (search) url += `search=${encodeURIComponent(search)}&`;
            if (category) url += `category=${encodeURIComponent(category)}&`;

            $.ajax({
                url: url,
                method: 'GET',
                success: (response) => {
                    this.renderEntries(response.entries);
                },
                error: (xhr) => {
                    const error = xhr.responseJSON?.error || 'Failed to load dictionary';
                    ErrorHandler.show({ message: error, type: 'Dictionary Error' });
                }
            });
        },

        renderEntries: function(entries) {
            const $tbody = $('#dictionary-entries-body');
            $tbody.empty();

            if (!entries || entries.length === 0) {
                $tbody.append(`
                    <tr>
                        <td colspan="5" style="text-align: center; padding: 20px; color: #666;">
                            No dictionary entries found. Add your first word above!
                        </td>
                    </tr>
                `);
                return;
            }

            entries.forEach((entry) => {
                const safeEnglish = this.escapeHtml(entry.english_word);
                const safeSanskrit = this.escapeHtml(entry.sanskrit_word);
                const safeTranslit = entry.transliteration ? this.escapeHtml(entry.transliteration) : '-';
                const safeCategory = entry.category ? this.escapeHtml(entry.category) : 'general';

                const $row = $(`
                    <tr style="border-bottom: 1px solid #dee2e6;">
                        <td style="padding: 10px;">${safeEnglish}</td>
                        <td style="padding: 10px; font-size: 18px; font-family: 'Noto Sans Devanagari', sans-serif;">${safeSanskrit}</td>
                        <td style="padding: 10px; font-style: italic;">${safeTranslit}</td>
                        <td style="padding: 10px;"><span class="category-badge">${safeCategory}</span></td>
                        <td style="padding: 10px; text-align: center;">
                            <button class="btn btn-sm btn-danger delete-entry-btn" data-id="${entry.id}" data-word="${safeEnglish}">
                                Delete
                            </button>
                        </td>
                    </tr>
                `);

                $tbody.append($row);
            });

            // Attach delete handlers
            $('.delete-entry-btn').on('click', function() {
                const id = $(this).data('id');
                const word = $(this).data('word');
                DictionaryManager.deleteEntry(id, word);
            });
        },

        addWord: function() {
            const english_word = $('#dict-english-word').val().trim();
            const sanskrit_word = $('#dict-sanskrit-word').val().trim();
            const transliteration = $('#dict-transliteration').val().trim();
            const meaning = $('#dict-meaning').val().trim();
            const category = $('#dict-category').val();

            if (!english_word || !sanskrit_word) {
                alert('English word and Sanskrit word are required');
                return;
            }

            $.ajax({
                url: `${API_BASE}/dictionary`,
                method: 'POST',
                contentType: 'application/json',
                data: JSON.stringify({
                    english_word,
                    sanskrit_word,
                    transliteration,
                    meaning,
                    category
                }),
                success: (response) => {
                    MessageHandler.show('Dictionary entry added successfully!');
                    this.clearForm();
                    this.loadEntries();
                },
                error: (xhr) => {
                    const error = xhr.responseJSON?.error || 'Failed to add entry';
                    ErrorHandler.show({ message: error, type: 'Dictionary Error' });
                }
            });
        },

        deleteEntry: function(id, word) {
            if (!confirm(`Are you sure you want to delete the word "${word}" from the dictionary?`)) {
                return;
            }

            $.ajax({
                url: `${API_BASE}/dictionary/${id}`,
                method: 'DELETE',
                success: (response) => {
                    MessageHandler.show('Dictionary entry deleted successfully!');
                    this.loadEntries();
                },
                error: (xhr) => {
                    const error = xhr.responseJSON?.error || 'Failed to delete entry';
                    ErrorHandler.show({ message: error, type: 'Dictionary Error' });
                }
            });
        },

        escapeHtml: function(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
    };

    // ==================== API Service ====================
    const API = {
        // Generic AJAX call with error handling
        call: function(endpoint, options = {}) {
            const settings = $.extend({
                url: API_BASE + endpoint,
                method: 'GET',
                dataType: 'json',
                xhrFields: { withCredentials: true },
                contentType: 'application/json'
            }, options);

            const request = $.ajax(settings);
            
            // Handle failures without throwing errors that cause "[object Object]"
            request.fail(function(xhr) {
                const error = {
                    message: xhr.responseJSON?.error || `HTTP Error ${xhr.status}`,
                    status: xhr.status,
                    url: settings.url,
                    response: xhr.responseJSON,
                    type: 'API Error'
                };
                ErrorHandler.show(error);
                console.error('API Call Failed:', error);
            });
            
            return request;
        },

        // Authentication
        login: function(email, password) {
            return this.call('/login', {
                method: 'POST',
                data: JSON.stringify({ email, password })
            });
        },

        signup: function(email, password) {
            return this.call('/signup', {
                method: 'POST',
                data: JSON.stringify({ email, password })
            });
        },

        logout: function() {
            return this.call('/logout', { method: 'POST' });
        },

        checkAuth: function() {
            return this.call('/check-auth');
        },

        // Courses
        getCourses: function() {
            return this.call('/courses');
        },

        getCourse: function(id) {
            return this.call(`/courses/${id}`);
        },

        createCourse: function(courseData) {
            return this.call('/courses', {
                method: 'POST',
                data: JSON.stringify(courseData)
            });
        },

        updateCourse: function(id, courseData) {
            return this.call(`/courses/${id}`, {
                method: 'PUT',
                data: JSON.stringify(courseData)
            });
        },

        deleteCourse: function(id) {
            return this.call(`/courses/${id}`, { method: 'DELETE' });
        },

        // Students & Assignments
        getStudents: function() {
            return this.call('/students');
        },

        getCourseAssignments: function(courseId) {
            return this.call(`/courses/${courseId}/assignments`);
        },

        assignCourse: function(courseId, studentIds) {
            return this.call(`/courses/${courseId}/assign`, {
                method: 'POST',
                data: JSON.stringify({ student_ids: studentIds })
            });
        },

        // Files
        uploadFile: function(courseId, file) {
            const formData = new FormData();
            formData.append('file', file);

            return $.ajax({
                url: `${API_BASE}/courses/${courseId}/upload`,
                method: 'POST',
                data: formData,
                processData: false,
                contentType: false,
                xhrFields: { withCredentials: true }
            });
        },

        deleteFile: function(fileId) {
            return this.call(`/files/${fileId}`, { method: 'DELETE' });
        },

        getFileDownloadUrl: function(fileId) {
            return `${API_BASE}/files/${fileId}/download`;
        }
    };

    // ==================== Error Handler ====================
    const ErrorHandler = {
        currentError: null,

        show: function(error) {
            this.currentError = error;

            console.error('Error:', error);

            $('#error-message-text').text(error.message || 'An unknown error occurred');
            $('#error-type').text(error.type || 'Error');
            $('#error-timestamp').text(new Date().toLocaleString());
            $('#error-url').text(error.url || 'N/A');
            $('#error-status').text(error.status || 'N/A');

            if (error.stack) {
                $('#error-stack').text(error.stack);
                $('#error-stack-section').show();
            } else {
                $('#error-stack-section').hide();
            }

            if (error.response) {
                $('#error-response').text(JSON.stringify(error.response, null, 2));
                $('#error-response-section').show();
            } else {
                $('#error-response-section').hide();
            }

            $('#error-details').hide();
            $('#error-widget').fadeIn(300);
        },

        close: function() {
            $('#error-widget').fadeOut(300);
        },

        toggleDetails: function() {
            $('#error-details').slideToggle(300);
            const $btn = $('#toggle-error-details');
            $btn.text($btn.text() === 'Show Details' ? 'Hide Details' : 'Show Details');
        },

        copyToClipboard: function() {
            const errorText = `
ERROR DETAILS
=============
Message: ${this.currentError.message}
Type: ${this.currentError.type || 'Error'}
Timestamp: ${new Date().toLocaleString()}
${this.currentError.url ? `URL: ${this.currentError.url}` : ''}
${this.currentError.status ? `Status Code: ${this.currentError.status}` : ''}
${this.currentError.stack ? `Stack Trace:\n${this.currentError.stack}` : ''}
            `.trim();

            navigator.clipboard.writeText(errorText).then(function() {
                MessageHandler.show('Error details copied to clipboard!');
            });
        }
    };

    // ==================== Message Handler ====================
    const MessageHandler = {
        show: function(message, type = 'success') {
            const $toast = $('<div>')
                .addClass('message-toast')
                .addClass(type)
                .text(message)
                .appendTo('body')
                .fadeIn(300);

            setTimeout(function() {
                $toast.fadeOut(300, function() {
                    $(this).remove();
                });
            }, 3000);
        }
    };

    // ==================== View Manager ====================
    const ViewManager = {
        show: function(viewName) {
            $('.view').hide();
            $(`#${viewName}-view`).fadeIn(300);
            AppState.currentView = viewName;
        },

        showLogin: function() {
            this.show('login');
            $('#login-email').focus();
        },

        showSignup: function() {
            this.show('signup');
            $('#signup-email').focus();
        },

        showAdminDashboard: async function() {
            this.show('admin');
            $('#admin-user-email').text(AppState.currentUser.email);
            CourseManager.loadCourses();

            // Load feature settings and update UI
            const features = await FeatureSettings.load();
            updateAIChatStatusUI(FeatureSettings.isEnabled('sanskrit_ai_chat'));

            // Add click handler for feature toggle button
            $('#toggle-ai-chat-feature-btn').off('click').on('click', async function() {
                const currentStatus = FeatureSettings.isEnabled('sanskrit_ai_chat');
                const newStatus = !currentStatus;

                try {
                    await FeatureSettings.toggle('sanskrit_ai_chat', newStatus);
                    updateAIChatStatusUI(newStatus);
                    showToast(`AI Chat feature ${newStatus ? 'enabled' : 'disabled'} successfully!`, 'success');
                } catch (error) {
                    showToast('Failed to update feature setting', 'error');
                }
            });
        },

        showStudentDashboard: async function() {
            this.show('student');
            $('#student-user-email').text(AppState.currentUser.email);
            CourseManager.loadCourses();

            // Load feature settings and show/hide chat button
            const features = await FeatureSettings.load();
            if (FeatureSettings.isEnabled('sanskrit_ai_chat')) {
                $('#toggle-ai-chat-btn').show();
            } else {
                $('#toggle-ai-chat-btn').hide();
            }
        }
    };

    // ==================== Authentication ====================
    const Auth = {
        init: function() {
            // Login form
            $('#login-form').on('submit', function(e) {
                e.preventDefault();
                const email = $('#login-email').val();
                const password = $('#login-password').val();
                Auth.login(email, password);
            });

            // Signup form
            $('#signup-form').on('submit', function(e) {
                e.preventDefault();
                const email = $('#signup-email').val();
                const password = $('#signup-password').val();
                const confirmPassword = $('#signup-confirm-password').val();

                if (password !== confirmPassword) {
                    ErrorHandler.show({ message: 'Passwords do not match', type: 'Validation Error' });
                    return;
                }

                if (password.length < 6) {
                    ErrorHandler.show({ message: 'Password must be at least 6 characters', type: 'Validation Error' });
                    return;
                }

                Auth.signup(email, password);
            });

            // Logout buttons
            $(document).on('click', '.logout-btn', function() {
                Auth.logout();
            });

            // Navigation links
            $('#show-signup').on('click', function(e) {
                e.preventDefault();
                ViewManager.showSignup();
            });

            $('#show-login').on('click', function(e) {
                e.preventDefault();
                ViewManager.showLogin();
            });

            // Check authentication on load
            this.checkAuth();
        },

        login: function(email, password) {
            const $btn = $('#login-form button[type="submit"]');
            $btn.prop('disabled', true).text('Logging in...');

            // Use enhanced auth handler if available
            if (window.authHandler && window.authHandler.login) {
                window.authHandler.login(email, password)
                    .then(function(result) {
                        AppState.currentUser = result.user;
                        MessageHandler.show('Login successful!');

                        if (result.user.role === 'admin') {
                            ViewManager.showAdminDashboard();
                        } else {
                            ViewManager.showStudentDashboard();
                        }
                    })
                    .catch(function(error) {
                        MessageHandler.show(error.message || 'Login failed', 'error');
                    })
                    .finally(function() {
                        $btn.prop('disabled', false).text('Login');
                    });
            } else {
                // Fallback to original API call
                API.login(email, password)
                    .done(function(result) {
                        AppState.currentUser = result.user;
                        MessageHandler.show('Login successful!');

                        if (result.user.role === 'admin') {
                            ViewManager.showAdminDashboard();
                        } else {
                            ViewManager.showStudentDashboard();
                        }
                    })
                    .fail(function() {
                        // Error already handled by API.call
                    })
                    .always(function() {
                        $btn.prop('disabled', false).text('Login');
                        $('#login-password').val('');
                    });
            }
        },

        signup: function(email, password) {
            const $btn = $('#signup-form button[type="submit"]');
            $btn.prop('disabled', true).text('Signing up...');

            // Use enhanced auth handler if available
            if (window.authHandler && window.authHandler.signup) {
                window.authHandler.signup(email, password)
                    .then(function(result) {
                        AppState.currentUser = result.user;
                        MessageHandler.show('Signup successful! You are now logged in.');
                        ViewManager.showStudentDashboard();
                    })
                    .catch(function(error) {
                        MessageHandler.show(error.message || 'Signup failed', 'error');
                    })
                    .finally(function() {
                        $btn.prop('disabled', false).text('Sign Up');
                        $('#signup-form')[0].reset();
                    });
            } else {
                // Fallback to original API call
                API.signup(email, password)
                    .done(function(result) {
                        AppState.currentUser = result.user;
                        MessageHandler.show('Signup successful! You are now logged in.');
                        ViewManager.showStudentDashboard();
                    })
                    .fail(function() {
                        // Error already shown by API.call
                    })
                    .always(function() {
                        $btn.prop('disabled', false).text('Sign Up');
                        $('#signup-form')[0].reset();
                    });
            }
        },

        logout: function() {
            // Use enhanced auth handler if available
            if (window.authHandler && window.authHandler.logout) {
                window.authHandler.logout();
            } else {
                // Fallback to original API call
                API.logout()
                    .done(function() {
                        AppState.currentUser = null;
                        MessageHandler.show('Logged out successfully');
                        ViewManager.showLogin();
                    })
                    .fail(function() {
                        // Still clear user and redirect on failure
                        AppState.currentUser = null;
                        ViewManager.showLogin();
                    });
            }
        },

        checkAuth: function() {
            API.checkAuth()
                .done(function(data) {
                    if (data.authenticated) {
                        AppState.currentUser = data.user;
                        if (data.user.role === 'admin') {
                            ViewManager.showAdminDashboard();
                        } else {
                            ViewManager.showStudentDashboard();
                        }
                    } else {
                        ViewManager.showLogin();
                    }
                })
                .fail(function() {
                    ViewManager.showLogin();
                });
        }
    };

    // ==================== Course Manager ====================
    const CourseManager = {
        init: function() {
            // Create course button
            $('#create-course-btn').on('click', function() {
                CourseManager.showCourseEditor();
            });

            // Course editor save
            $('#save-course-btn').on('click', function() {
                CourseManager.saveCourse();
            });

            // Course editor cancel (both close X and Cancel button)
            $('#cancel-course-editor, .close-course-editor').on('click', function() {
                CourseManager.hideCourseEditor();
            });

            // File upload - Add file button
            $('#add-file-btn').on('click', function() {
                CourseManager.addFile();
            });

            // Course view close (both X button and Close button)
            $('#close-course-view, .close-course-view-btn').on('click', function() {
                CourseManager.hideCourseView();
            });

            // Event delegation for dynamic buttons
            $(document).on('click', '.view-course-btn', function() {
                const courseId = $(this).data('course-id');
                CourseManager.viewCourse(courseId);
            });

            $(document).on('click', '.edit-course-btn', function() {
                const courseId = $(this).data('course-id');
                CourseManager.editCourse(courseId);
            });

            $(document).on('click', '.delete-course-btn', function() {
                const courseId = $(this).data('course-id');
                const courseTitle = $(this).data('course-title');
                try {
                    CourseManager.deleteCourse(courseId, courseTitle);
                } catch (error) {
                    console.error('Error in delete course handler:', error);
                    ErrorHandler.show({
                        message: 'Failed to delete course: ' + (error.message || error),
                        type: 'Delete Error'
                    });
                }
            });

            $(document).on('click', '.assign-course-btn', function() {
                const courseId = $(this).data('course-id');
                const courseTitle = $(this).data('course-title');
                CourseManager.showAssignmentModal(courseId, courseTitle);
            });

            $(document).on('click', '.btn-remove-file', function() {
                const fileId = $(this).data('file-id');
                const tempIndex = $(this).data('temp-index');
                CourseManager.removeFile(fileId, tempIndex);
            });
        },

        loadCourses: function() {
            const isAdmin = AppState.currentUser && AppState.currentUser.role === 'admin';

            // Use correct IDs based on role
            const loadingId = isAdmin ? '#courses-loading' : '#courses-loading-student';
            const gridId = isAdmin ? '#courses-grid' : '#courses-grid-student';
            const emptyId = isAdmin ? '#courses-empty' : '#courses-empty-student';

            $(loadingId).show();
            $(gridId).empty();
            $(emptyId).hide();

            API.getCourses()
                .done(function(data) {
                    AppState.courses = data.courses || [];
                    CourseManager.renderCourses();
                })
                .fail(function() {
                    $(loadingId).hide();
                });
        },

        renderCourses: function() {
            const isAdmin = AppState.currentUser.role === 'admin';

            // Use correct IDs based on role
            const loadingId = isAdmin ? '#courses-loading' : '#courses-loading-student';
            const gridId = isAdmin ? '#courses-grid' : '#courses-grid-student';
            const emptyId = isAdmin ? '#courses-empty' : '#courses-empty-student';

            $(loadingId).hide();
            const $grid = $(gridId).empty();

            if (AppState.courses.length === 0) {
                $(emptyId).show();
                return;
            }

            $(emptyId).hide();

            AppState.courses.forEach(function(course) {
                const $card = $(`
                    <div class="course-card">
                        <h3>${$('<div>').text(course.title).html()}</h3>
                        <p class="course-description">${$('<div>').text(course.description || '').html()}</p>
                        <p class="course-meta">
                            Created: ${new Date(course.created_at).toLocaleDateString()}
                        </p>
                        <div class="course-actions">
                            <button class="btn btn-primary btn-sm view-course-btn" data-course-id="${course.id}">
                                View
                            </button>
                            ${isAdmin ? `
                                <button class="btn btn-secondary btn-sm edit-course-btn" data-course-id="${course.id}">
                                    Edit
                                </button>
                                <button class="btn btn-secondary btn-sm assign-course-btn"
                                        data-course-id="${course.id}"
                                        data-course-title="${$('<div>').text(course.title).html()}">
                                    Assign Students
                                </button>
                                <button class="btn btn-danger btn-sm delete-course-btn"
                                        data-course-id="${course.id}"
                                        data-course-title="${$('<div>').text(course.title).html()}">
                                    Delete
                                </button>
                            ` : ''}
                        </div>
                    </div>
                `);
                $grid.append($card);
            });
        },

        showCourseEditor: function(courseId = null) {
            AppState.editingCourse = courseId;
            AppState.courseFiles = [];

            // Initialize Quill editor for course content if not already initialized
            if (!AppState.courseContentEditor) {
                AppState.courseContentEditor = new Quill('#course-content-editor', {
                    theme: 'snow',
                    modules: {
                        toolbar: [
                            [{ 'header': [1, 2, 3, false] }],
                            ['bold', 'italic', 'underline', 'strike'],
                            [{ 'list': 'ordered'}, { 'list': 'bullet' }],
                            [{ 'indent': '-1'}, { 'indent': '+1' }],
                            [{ 'align': [] }],
                            ['link'],
                            ['clean']
                        ]
                    },
                    placeholder: 'Enter course content here... Supports any language including Sanskrit, Hindi, etc.'
                });

                // Initialize Sanskrit keyboard
                SanskritKeyboard.init();
            }

            if (courseId) {
                // Editing existing course
                $('#course-editor-title-text').text('Edit Course');
                const course = AppState.courses.find(c => c.id === courseId);
                if (course) {
                    $('#course-title').val(course.title);
                    $('#course-description').val(course.description);

                    // Set content in Quill editor
                    if (course.content_richtext) {
                        AppState.courseContentEditor.root.innerHTML = course.content_richtext;
                    } else {
                        AppState.courseContentEditor.setText('');
                    }

                    // Load existing files
                    CourseManager.loadCourseFiles(courseId);
                }
            } else {
                // Creating new course
                $('#course-editor-title-text').text('Create Course');
                $('#course-editor-form')[0].reset();

                // Clear Quill editor
                AppState.courseContentEditor.setText('');

                CourseManager.renderCourseFiles();
            }

            $('#course-editor-modal').fadeIn(300);
        },

        hideCourseEditor: function() {
            $('#course-editor-modal').fadeOut(300);
            AppState.editingCourse = null;
        },

        saveCourse: function() {
            const title = $('#course-title').val().trim();
            const description = $('#course-description').val().trim();

            if (!title) {
                ErrorHandler.show({ message: 'Course title is required', type: 'Validation Error' });
                return;
            }

            // Get content from Quill editor
            const content_richtext = AppState.courseContentEditor ?
                AppState.courseContentEditor.root.innerHTML : '';

            const courseData = {
                title,
                description,
                content_richtext
            };
            const $btn = $('#save-course-btn');
            $btn.prop('disabled', true).text('Saving...');

            const apiCall = AppState.editingCourse
                ? API.updateCourse(AppState.editingCourse, courseData)
                : API.createCourse(courseData);

            apiCall
                .done(function(response) {
                    const isNewCourse = !AppState.editingCourse;
                    const courseId = response.course?.id || AppState.editingCourse;

                    // If new course with pending files, upload them
                    if (isNewCourse && AppState.courseFiles.length > 0 && courseId) {
                        $btn.text('Uploading files...');
                        CourseManager.uploadPendingFiles(courseId)
                            .then(function() {
                                MessageHandler.show('Course and files saved successfully!');
                                CourseManager.hideCourseEditor();
                                CourseManager.loadCourses();
                            })
                            .catch(function() {
                                MessageHandler.show('Course saved, but some files failed to upload');
                                CourseManager.hideCourseEditor();
                                CourseManager.loadCourses();
                            })
                            .always(function() {
                                $btn.prop('disabled', false).text('Save Course');
                            });
                    } else {
                        MessageHandler.show(AppState.editingCourse ? 'Course updated successfully!' : 'Course created successfully!');
                        CourseManager.hideCourseEditor();
                        CourseManager.loadCourses();
                        $btn.prop('disabled', false).text('Save Course');
                    }
                })
                .fail(function() {
                    // Error already shown
                    $btn.prop('disabled', false).text('Save Course');
                });
        },

        deleteCourse: function(courseId, courseTitle) {
            if (!confirm(`Are you sure you want to delete "${courseTitle}"?`)) {
                return;
            }

            API.deleteCourse(courseId)
                .done(function() {
                    MessageHandler.show('Course deleted successfully!');
                    CourseManager.loadCourses();
                })
                .fail(function(xhr, textStatus, errorThrown) {
                    // Error is already shown by API.call, but we can handle specific cases
                    console.error('Delete course failed:', {
                        status: xhr.status,
                        error: xhr.responseJSON?.error,
                        textStatus: textStatus
                    });
                });
        },

        editCourse: function(courseId) {
            CourseManager.showCourseEditor(courseId);
        },

        // File upload handlers
        renderCourseFiles: function() {
            const $list = $('#uploaded-files-list');
            $list.empty();

            // Ensure courseFiles is always an array
            if (!AppState.courseFiles || !Array.isArray(AppState.courseFiles)) {
                AppState.courseFiles = [];
            }

            if (AppState.courseFiles.length === 0) {
                $list.html('<p style="color: #999; font-style: italic;">No files uploaded yet</p>');
                return;
            }

            AppState.courseFiles.forEach(function(file) {
                const fileTypeIcon = file.file_type === 'audio' ? '🎵' : '📄';
                const $item = $(`
                    <div class="uploaded-file-item" data-file-id="${file.id || ''}">
                        <div class="uploaded-file-info">
                            <div class="uploaded-file-name">${fileTypeIcon} ${file.filename}</div>
                            ${file.description ? `<div class="uploaded-file-description">${file.description}</div>` : ''}
                            <div class="uploaded-file-meta">Type: ${file.file_type === 'audio' ? 'Audio' : 'PDF'}</div>
                        </div>
                        <div class="uploaded-file-actions">
                            <button class="btn-remove-file" data-file-id="${file.id || ''}" data-temp-index="${AppState.courseFiles.indexOf(file)}">Remove</button>
                        </div>
                    </div>
                `);
                $list.append($item);
            });
        },

        addFile: function() {
            const fileInput = document.getElementById('file-upload-input');
            const file = fileInput.files[0];
            const fileType = $('#file-type-select').val();
            const description = $('#file-description-input').val().trim();

            if (!file) {
                ErrorHandler.show({ message: 'Please select a file', type: 'Validation Error' });
                return;
            }

            // Validate file type
            const fileName = file.name.toLowerCase();
            if (fileType === 'document' && !fileName.endsWith('.pdf')) {
                ErrorHandler.show({ message: 'Please select a PDF file for documents', type: 'Validation Error' });
                return;
            }
            if (fileType === 'audio' && !fileName.match(/\.(mp3|wav|ogg|m4a)$/)) {
                ErrorHandler.show({ message: 'Please select an audio file (MP3, WAV, OGG, or M4A)', type: 'Validation Error' });
                return;
            }

            if (!AppState.editingCourse) {
                // For new courses, store file temporarily
                AppState.courseFiles.push({
                    file: file,
                    filename: file.name,
                    file_type: fileType,
                    description: description
                });
                CourseManager.renderCourseFiles();
                fileInput.value = '';
                $('#file-description-input').val('');
                MessageHandler.show('File added. Save the course to upload files.');
            } else {
                // For existing courses, upload immediately
                const $btn = $('#add-file-btn');
                $btn.prop('disabled', true).text('Uploading...');

                const formData = new FormData();
                formData.append('file', file);
                formData.append('file_type', fileType);
                formData.append('description', description);

                $.ajax({
                    url: `/api/courses/${AppState.editingCourse}/upload`,
                    method: 'POST',
                    data: formData,
                    processData: false,
                    contentType: false,
                    success: function(response) {
                        AppState.courseFiles.push(response.file);
                        CourseManager.renderCourseFiles();
                        fileInput.value = '';
                        $('#file-description-input').val('');
                        MessageHandler.show('File uploaded successfully!');
                    },
                    error: function(xhr) {
                        const error = xhr.responseJSON?.error || 'File upload failed';
                        ErrorHandler.show({ message: error, type: 'Upload Error' });
                    },
                    complete: function() {
                        $btn.prop('disabled', false).text('Add File');
                    }
                });
            }
        },

        removeFile: function(fileId, tempIndex) {
            if (fileId) {
                // Remove from server
                if (!confirm('Are you sure you want to remove this file?')) {
                    return;
                }

                API.deleteFile(fileId)
                    .done(function() {
                        AppState.courseFiles = AppState.courseFiles.filter(f => f.id != fileId);
                        CourseManager.renderCourseFiles();
                        MessageHandler.show('File removed successfully!');
                    });
            } else {
                // Remove from temporary list
                AppState.courseFiles.splice(tempIndex, 1);
                CourseManager.renderCourseFiles();
            }
        },

        loadCourseFiles: function(courseId) {
            API.getCourse(courseId)
                .done(function(data) {
                    AppState.courseFiles = (data.course && data.course.files) ? data.course.files : [];
                    CourseManager.renderCourseFiles();
                })
                .fail(function() {
                    AppState.courseFiles = [];
                    CourseManager.renderCourseFiles();
                });
        },

        uploadPendingFiles: function(courseId) {
            const filesToUpload = AppState.courseFiles.filter(f => f.file);
            if (filesToUpload.length === 0) {
                return $.Deferred().resolve();
            }

            const uploadPromises = filesToUpload.map(function(fileData) {
                const formData = new FormData();
                formData.append('file', fileData.file);
                formData.append('file_type', fileData.file_type);
                formData.append('description', fileData.description);

                return $.ajax({
                    url: `/api/courses/${courseId}/upload`,
                    method: 'POST',
                    data: formData,
                    processData: false,
                    contentType: false
                });
            });

            return $.when.apply($, uploadPromises);
        },

        viewCourse: function(courseId) {
            API.getCourse(courseId)
                .done(function(data) {
                    const course = data.course;
                    $('#course-view-title').text(course.title);
                    $('#course-view-meta').text(`Created: ${new Date(course.created_at).toLocaleDateString()}`);

                    if (course.description) {
                        $('#course-view-description').html(`<h3>Description</h3><p>${$('<div>').text(course.description).html()}</p>`).show();
                    } else {
                        $('#course-view-description').hide();
                    }

                    // Render course sections
                    if (course.sections && course.sections.length > 0) {
                        const $sectionsContainer = $('#course-sections-container').empty();

                        course.sections.forEach(function(section) {
                            const $section = $('<div>').addClass('course-section');

                            // Section header
                            $section.append(`<h3>Section ${section.section_number}: ${$('<div>').text(section.title).html()}</h3>`);

                            // Section description
                            if (section.description) {
                                $section.append(`<p>${$('<div>').text(section.description).html()}</p>`);
                            }

                            // Documents section
                            if (section.documents && section.documents.length > 0) {
                                const $docsDiv = $('<div>').addClass('section-documents');
                                $docsDiv.append('<h4>Documents</h4>');

                                section.documents.forEach(function(doc) {
                                    const safeFilename = $('<div>').text(doc.filename).html();
                                    const safeDescription = doc.description ? $('<div>').text(doc.description).html() : '';

                                    const $docItem = $(`
                                        <div class="section-file-item" onclick="PDFViewer.open(${doc.id}, '${safeFilename}')" style="cursor: pointer;">
                                            <div class="section-file-icon">📄</div>
                                            <div class="section-file-info">
                                                <div class="section-file-name">${safeFilename}</div>
                                                ${safeDescription ? `<div class="section-file-description">${safeDescription}</div>` : ''}
                                            </div>
                                        </div>
                                    `);
                                    $docsDiv.append($docItem);
                                });

                                $section.append($docsDiv);
                            }

                            // Audio section
                            if (section.audio && section.audio.length > 0) {
                                const $audioDiv = $('<div>').addClass('section-audio');
                                $audioDiv.append('<h4>Audio</h4>');

                                section.audio.forEach(function(audio) {
                                    const safeFilename = $('<div>').text(audio.filename).html();
                                    const safeDescription = audio.description ? $('<div>').text(audio.description).html() : '';

                                    const $audioItem = $(`
                                        <div class="section-file-item" onclick="AudioPlayer.open(${audio.id}, '${safeFilename}')" style="cursor: pointer;">
                                            <div class="section-file-icon">🎵</div>
                                            <div class="section-file-info">
                                                <div class="section-file-name">${safeFilename}</div>
                                                ${safeDescription ? `<div class="section-file-description">${safeDescription}</div>` : ''}
                                            </div>
                                        </div>
                                    `);
                                    $audioDiv.append($audioItem);
                                });

                                $section.append($audioDiv);
                            }

                            $sectionsContainer.append($section);
                        });
                    } else {
                        $('#course-sections-container').empty();
                    }

                    if (course.lyrics) {
                        $('#course-view-lyrics').html(`<h3>Lyrics</h3><div class="course-content">${course.lyrics}</div>`).show();
                    } else {
                        $('#course-view-lyrics').hide();
                    }

                    if (course.audio) {
                        $('#course-view-audio').html(`<h3>Audio Content</h3><div class="course-content">${course.audio}</div>`).show();
                    } else {
                        $('#course-view-audio').hide();
                    }

                    // Display course content if available
                    if (course.content_richtext && course.content_richtext.trim() !== '' && course.content_richtext !== '<p><br></p>') {
                        $('#course-view-content').html(`<h3>Course Content</h3><div class="course-content ql-editor">${course.content_richtext}</div>`).show();
                    } else {
                        $('#course-view-content').hide();
                    }

                    if (course.files && course.files.length > 0) {
                        const $filesList = $('#course-view-files-list').empty();
                        course.files.forEach(function(file) {
                            const fileTypeIcon = file.file_type === 'audio' ? '🎵' : '📄';
                            const fileTypeName = file.file_type === 'audio' ? 'Audio' : 'PDF';
                            const safeFilename = $('<div>').text(file.filename).html();
                            const safeDescription = file.description ? $('<div>').text(file.description).html() : '';

                            const clickHandler = file.file_type === 'audio'
                                ? `AudioPlayer.open(${file.id}, '${safeFilename}')`
                                : `PDFViewer.open(${file.id}, '${safeFilename}')`;

                            const $fileItem = $(`
                                <div class="uploaded-file-item" style="cursor: pointer;" onclick="${clickHandler}">
                                    <div class="uploaded-file-info">
                                        <div class="uploaded-file-name">${fileTypeIcon} ${safeFilename}</div>
                                        ${safeDescription ? `<div class="uploaded-file-description">${safeDescription}</div>` : ''}
                                        <div class="uploaded-file-meta">Type: ${fileTypeName}</div>
                                    </div>
                                </div>
                            `);
                            $filesList.append($fileItem);
                        });
                        $('#course-view-files').show();
                    } else {
                        $('#course-view-files').hide();
                    }

                    $('#course-view-modal').fadeIn(300);
                })
                .fail(function() {
                    // Error already shown
                });
        },

        hideCourseView: function() {
            $('#course-view-modal').fadeOut(300);
        },

        showAssignmentModal: function(courseId, courseTitle) {
            AppState.assigningCourse = courseId;
            $('#assignment-course-title').text(courseTitle);
            $('#assignment-loading').show();
            $('#assignment-students-list').hide();
            $('#save-assignment-btn').prop('disabled', true);

            // Load students and current assignments
            $.when(API.getStudents(), API.getCourseAssignments(courseId))
                .done(function(studentsResp, assignmentsResp) {
                    const students = studentsResp[0].students || [];
                    const assignments = assignmentsResp[0].students || [];
                    const assignedIds = assignments.map(s => s.id);

                    AppState.students = students;

                    const $list = $('#assignment-students-list').empty();

                    students.forEach(function(student) {
                        const isChecked = assignedIds.includes(student.id);
                        const $label = $(`
                            <label class="student-checkbox">
                                <input type="checkbox" value="${student.id}" ${isChecked ? 'checked' : ''}>
                                ${$('<div>').text(student.email).html()}
                            </label>
                        `);
                        $list.append($label);
                    });

                    CourseManager.updateAssignmentCount();

                    $('#assignment-loading').hide();
                    $('#assignment-students-list').show();
                    $('#save-assignment-btn').prop('disabled', false);
                })
                .fail(function() {
                    $('#assignment-loading').hide();
                    ErrorHandler.show({ message: 'Failed to load students', type: 'Load Error' });
                });

            // Handle checkbox changes
            $('#assignment-students-list').off('change').on('change', 'input[type="checkbox"]', function() {
                CourseManager.updateAssignmentCount();
            });

            $('#assignment-modal').fadeIn(300);
        },

        hideAssignmentModal: function() {
            $('#assignment-modal').fadeOut(300);
            AppState.assigningCourse = null;
        },

        updateAssignmentCount: function() {
            const count = $('#assignment-students-list input:checked').length;
            $('#assignment-count').text(`Currently assigned: ${count} student${count !== 1 ? 's' : ''}`);
            $('#save-assignment-btn').text(`Save Assignment (${count} student${count !== 1 ? 's' : ''})`);
        },

        saveAssignment: function() {
            const selectedIds = $('#assignment-students-list input:checked').map(function() {
                return parseInt($(this).val());
            }).get();

            const $btn = $('#save-assignment-btn');
            $btn.prop('disabled', true).text('Assigning...');

            API.assignCourse(AppState.assigningCourse, selectedIds)
                .done(function() {
                    MessageHandler.show(selectedIds.length > 0
                        ? 'Course assigned successfully!'
                        : 'All assignments cleared');
                    CourseManager.hideAssignmentModal();
                })
                .fail(function() {
                    // Error already shown
                })
                .always(function() {
                    $btn.prop('disabled', false);
                    CourseManager.updateAssignmentCount();
                });
        }
    };

    // ==================== Modal Handlers ====================
    const ModalHandlers = {
        init: function() {
            // Close modals when clicking overlay
            $('.modal-overlay').on('click', function(e) {
                if (e.target === this) {
                    $(this).fadeOut(300);
                }
            });

            // Close buttons
            $('.modal-close').on('click', function() {
                $(this).closest('.modal-overlay').fadeOut(300);
            });

            // Error widget handlers
            $('#close-error-widget').on('click', function() {
                ErrorHandler.close();
            });

            $('#toggle-error-details').on('click', function() {
                ErrorHandler.toggleDetails();
            });

            $('#copy-error-btn').on('click', function() {
                ErrorHandler.copyToClipboard();
            });

            // Assignment modal handlers (both X button and Cancel button)
            $('#cancel-assignment, .cancel-assignment-btn').on('click', function() {
                CourseManager.hideAssignmentModal();
            });

            $('#save-assignment-btn').on('click', function() {
                CourseManager.saveAssignment();
            });

            // PDF Viewer handlers
            $('#close-pdf-viewer, #close-pdf-viewer-btn').on('click', function() {
                PDFViewer.close();
            });

            // Audio Player handlers
            $('#close-audio-player, #close-audio-player-btn').on('click', function() {
                AudioPlayer.close();
            });
        }
    };

    // ==================== PDF Viewer ====================
    const PDFViewer = {
        open: function(fileId, filename) {
            $('#pdf-viewer-title').text(filename || 'Document Viewer');
            $('#pdf-viewer-modal').fadeIn(300);

            // Fetch the actual file URL from the server
            $.ajax({
                url: `${API_BASE}/files/${fileId}/url`,
                method: 'GET',
                success: function(response) {
                    $('#pdf-viewer-iframe').attr('src', response.url);
                },
                error: function() {
                    ErrorHandler.show({ message: 'Failed to load PDF', type: 'File Error' });
                    PDFViewer.close();
                }
            });
        },
        close: function() {
            $('#pdf-viewer-modal').fadeOut(300);
            setTimeout(function() {
                $('#pdf-viewer-iframe').attr('src', ''); // Clear iframe after fade
            }, 300);
        }
    };

    // ==================== Audio Player ====================
    const AudioPlayer = {
        open: function(fileId, filename) {
            const fileExt = filename.toLowerCase().split('.').pop();
            let mimeType = 'audio/mpeg'; // default

            if (fileExt === 'mp3') mimeType = 'audio/mpeg';
            else if (fileExt === 'mp4') mimeType = 'audio/mp4';
            else if (fileExt === 'wav') mimeType = 'audio/wav';
            else if (fileExt === 'ogg') mimeType = 'audio/ogg';
            else if (fileExt === 'm4a') mimeType = 'audio/mp4';
            else if (fileExt === 'aac') mimeType = 'audio/aac';
            else if (fileExt === 'flac') mimeType = 'audio/flac';

            $('#audio-player-title').text(filename || 'Audio Player');
            $('#audio-player-modal').fadeIn(300);

            // Fetch the actual file URL from the server
            $.ajax({
                url: `${API_BASE}/files/${fileId}/url`,
                method: 'GET',
                success: function(response) {
                    $('#audio-source').attr('src', response.url).attr('type', mimeType);
                    $('#audio-player')[0].load();
                    $('#audio-info').html('<p><strong>File:</strong> ' + (filename || 'Unknown') + '</p>');
                },
                error: function() {
                    ErrorHandler.show({ message: 'Failed to load audio', type: 'File Error' });
                    AudioPlayer.close();
                }
            });
        },
        close: function() {
            const player = $('#audio-player')[0];
            player.pause();
            $('#audio-player-modal').fadeOut(300);
            setTimeout(function() {
                $('#audio-source').attr('src', '');
            }, 300);
        }
    };

    // Make PDFViewer and AudioPlayer globally accessible
    window.PDFViewer = PDFViewer;
    window.AudioPlayer = AudioPlayer;

    // ==================== Global Error Handlers ====================
    window.onerror = function(message, source, lineno, colno, error) {
        // Skip showing error widget for "[object Object]" errors from jQuery
        if (message && message.includes('[object Object]')) {
            console.error('Skipping [object Object] error display:', {
                message, source, lineno, colno, error
            });
            return true;
        }
        
        try {
            if (typeof ErrorHandler !== 'undefined' && ErrorHandler.show) {
                ErrorHandler.show({
                    message: message,
                    type: 'JavaScript Error',
                    url: source,
                    stack: error?.stack,
                    details: `Line ${lineno}, Column ${colno}`
                });
            } else {
                console.error('JavaScript Error (ErrorHandler not available):', {
                    message, source, lineno, colno, error
                });
            }
        } catch (e) {
            console.error('Error in error handler:', e);
        }
        return true;
    };

    window.onunhandledrejection = function(event) {
        const error = event.reason;
        
        // Skip showing error widget for jQuery AJAX failures that are already handled
        if (error && error.status && error.responseText !== undefined) {
            console.log('Skipping error widget for handled AJAX failure:', error.status);
            event.preventDefault();
            return;
        }
        
        let message;
        
        // Better error message handling
        if (typeof error === 'string') {
            message = error;
        } else if (error && error.message) {
            message = error.message;
        } else if (error && error.details && error.details.message) {
            message = error.details.message;
        } else {
            message = 'An unknown error occurred';
            console.error('Unhandled rejection with unclear error:', error);
        }
        
        // Only show error widget for genuine unhandled errors
        if (message !== 'An unknown error occurred' || !error.status) {
            ErrorHandler.show({
                message: message,
                type: 'Unhandled Promise Rejection',
                url: error.url || (error.details && error.details.url),
                status: error.status || (error.details && error.details.status),
                response: error.response || (error.details && error.details.response),
                stack: error.stack
            });
        }
        
        event.preventDefault();
    };

    // ==================== Global Utility Functions ====================
    
    // Make these functions available globally for auth handler
    window.updateUserDisplay = function(user) {
        if (user && user !== AppState.currentUser) {
            AppState.currentUser = user;
            // Refresh display if needed
            if (ViewManager.currentView !== 'login') {
                ViewManager.updateUserInfo();
            }
        }
    };
    
    window.clearUserState = function() {
        AppState.currentUser = null;
        // Clear any cached data
        AppState.courses = [];
        AppState.students = [];
        AppState.editingCourse = null;
        AppState.viewingCourse = null;
        AppState.assigningCourse = null;
    };

    // ==================== Initialize Application ====================
    $(document).ready(function() {
        try {
            console.log('jQuery Student Course Management System initialized');

            // Initialize components safely
            if (typeof Auth !== 'undefined' && Auth.init) {
                Auth.init();
            }

            if (typeof CourseManager !== 'undefined' && CourseManager.init) {
                CourseManager.init();
            }

            if (typeof ModalHandlers !== 'undefined' && ModalHandlers.init) {
                ModalHandlers.init();
            }

            // Initialize AI Chat for students
            if (typeof AIChat !== 'undefined' && AIChat.init) {
                AIChat.init();
            }

            // Initialize Dictionary Manager for admins
            if (typeof DictionaryManager !== 'undefined' && DictionaryManager.init) {
                DictionaryManager.init();
            }

            console.log('Application initialization completed successfully');

        } catch (error) {
            console.error('Error during application initialization:', error);
            // Don't show error widget during init as it might not be ready
            if (typeof ErrorHandler !== 'undefined' && ErrorHandler.show) {
                setTimeout(function() {
                    ErrorHandler.show({
                        message: 'Application failed to initialize: ' + error.message,
                        type: 'Initialization Error',
                        stack: error.stack
                    });
                }, 1000);
            }
        }
    });

})(jQuery);
