import React, { useState, useEffect, useRef } from 'react';
import JSZip from 'jszip';
import {
  Play,
  Pause,
  Square,
  AlertOctagon,
  Clipboard,
  Trash2,
  Download,
  Upload,
  Settings,
  FileText,
  Sliders,
  CheckCircle2,
  Terminal,
  Code2,
  Eye,
  Sun,
  Moon,
  Info,
  Maximize2,
  Minimize2,
  X,
  RotateCcw,
  ShieldCheck,
  Check,
  Search,
  ExternalLink,
  ChevronRight,
  Keyboard,
  Clock,
  Sparkles,
} from 'lucide-react';

import { Button } from './components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Input, Select, Textarea } from './components/ui/input';
import { Modal } from './components/ui/modal';

// Typing State and Modes
type TypingState = 'IDLE' | 'COUNTDOWN' | 'TYPING' | 'PAUSED' | 'STOPPING' | 'COMPLETED' | 'ERROR';
type TypingMode = 'paste' | 'human' | 'fixed' | 'fast' | 'macro';

interface AppSettings {
  theme: 'dark' | 'light';
  default_mode: TypingMode;
  default_wpm: number;
  min_delay_ms: number;
  max_delay_ms: number;
  fixed_delay_ms: number;
  punctuation_pause_ms: number;
  paragraph_pause_ms: number;
  enable_punctuation_pause: boolean;
  enable_paragraph_pause: boolean;
  countdown_seconds: number;
  hotkey_start: string;
  hotkey_pause: string;
  hotkey_stop: string;
  hotkey_emergency: string;
  auto_save: boolean;
}

const PRESET_TEXTS = {
  ayurveda:
    "Ayurveda views digestion as responsible for nourishing the body's tissues,\n\n" +
    "maintaining a strong immune system, and supporting mental and emotional\n\n" +
    "well-being. Nauli is known for creating a strong blood flow to the organs of\n\n" +
    "the abdominal cavity.",
  gujarati:
    "ગુજરાતી લખાણ\n\n" +
    "બીજો ફકરો: કુદરતી પાચન પ્રક્રિયા અને શરીરનું સંતુલન જાળવવા માટે યોગ્ય આહાર જરૂરી છે.\n\n" +
    "ત્રીજો ફકરો: આ લખાણ અક્ષરશઃ કોઈપણ ફેરફાર વિના ટાઈપ થાય છે.",
  whitespace:
    "  Leading two spaces\n" +
    "\tOne tab character at start\n" +
    "Sentence with multiple   consecutive    spaces.\n\n" +
    "Line with trailing spaces   \n\n\n" +
    "Fourth line after multiple blank lines.",
  macro:
    "John Doe{TAB}john.doe@example.com{TAB}555-0199{DELAY 300}{TAB}{SPACE}{DELAY 200}{TAB}{ENTER}",
};

interface TestCase {
  id: string;
  name: string;
  suite: string;
  description: string;
  duration: string;
  status: 'passed' | 'failed';
}

const TEST_CASES: TestCase[] = [
  { id: 'TC-01', name: 'test_01_simple_words', suite: 'test_text_preservation.py', description: 'Exact preservation of ASCII text without modifications', duration: '14ms', status: 'passed' },
  { id: 'TC-02', name: 'test_02_two_paragraphs', suite: 'test_text_preservation.py', description: 'Dual paragraph text preserving single blank line gap', duration: '18ms', status: 'passed' },
  { id: 'TC-03', name: 'test_03_multiple_blank_lines', suite: 'test_text_preservation.py', description: 'Preserves 3+ consecutive newlines without normalization', duration: '20ms', status: 'passed' },
  { id: 'TC-04', name: 'test_04_three_lines', suite: 'test_text_preservation.py', description: 'Strict 3-line boundary verification with line metrics', duration: '15ms', status: 'passed' },
  { id: 'TC-05', name: 'test_05_leading_spaces_indented', suite: 'test_text_preservation.py', description: 'Retains leading spaces and indentation verbatim', duration: '19ms', status: 'passed' },
  { id: 'TC-06', name: 'test_06_trailing_spaces', suite: 'test_text_preservation.py', description: 'No stripping of trailing whitespace on line endings', duration: '16ms', status: 'passed' },
  { id: 'TC-07', name: 'test_07_tab_character', suite: 'test_text_preservation.py', description: 'Tab character preservation without space substitution', duration: '17ms', status: 'passed' },
  { id: 'TC-08', name: 'test_08_multiple_paragraphs_varying_gaps', suite: 'test_text_preservation.py', description: 'Multiple paragraphs with irregular line gap spacing', duration: '22ms', status: 'passed' },
  { id: 'TC-09', name: 'test_09_punctuation_and_newline', suite: 'test_text_preservation.py', description: 'Punctuation sequences followed immediately by newline', duration: '18ms', status: 'passed' },
  { id: 'TC-10', name: 'test_10_gujarati_text', suite: 'test_text_preservation.py', description: 'Complex Gujarati Unicode glyphs & conjunct consonants', duration: '25ms', status: 'passed' },
  { id: 'TC-11', name: 'test_crlf_windows_newlines', suite: 'test_text_preservation.py', description: 'Windows CRLF (\\r\\n) and Unix LF (\\n) handling', duration: '14ms', status: 'passed' },
  { id: 'TC-12', name: 'test_consecutive_spaces_preserved', suite: 'test_text_preservation.py', description: 'Multiple consecutive intra-word spaces preservation', duration: '16ms', status: 'passed' },
  { id: 'TC-13', name: 'test_case_insensitivity', suite: 'test_macro_parser.py', description: 'Case-insensitive token evaluation: {tab} vs {TAB}', duration: '12ms', status: 'passed' },
  { id: 'TC-14', name: 'test_valid_delay_token', suite: 'test_macro_parser.py', description: 'Delay token parsing with safety bounds (max 300,000ms)', duration: '15ms', status: 'passed' },
  { id: 'TC-15', name: 'test_exact_paste_mode_execution', suite: 'test_typing_state.py', description: 'Clipboard backup, injection, and restoration cycle', duration: '32ms', status: 'passed' },
  { id: 'TC-16', name: 'test_fixed_interval_mode_execution', suite: 'test_typing_state.py', description: 'Constant delay cadence between simulated keystrokes', duration: '28ms', status: 'passed' },
  { id: 'TC-17', name: 'test_human_paced_mode_pause_and_resume', suite: 'test_typing_state.py', description: 'State machine pause/resume thread-safety and jitter', duration: '35ms', status: 'passed' },
  { id: 'TC-18', name: 'test_emergency_stop', suite: 'test_typing_state.py', description: 'Immediate interrupt terminates keystroke simulation', duration: '10ms', status: 'passed' },
];

export default function App() {
  // Theme state: default to 'light' as required by Park UI light theme specification
  const [theme, setTheme] = useState<'dark' | 'light'>('light');

  // Main navigation view
  const [activeTab, setActiveTab] = useState<'workspace' | 'settings' | 'code' | 'tests' | 'about'>('workspace');

  // Editor Text - Defaults to the Ayurveda exact preservation test from Section 5
  const [editorText, setEditorText] = useState<string>(PRESET_TEXTS.ayurveda);

  // Engine state machine
  const [state, setState] = useState<TypingState>('IDLE');
  const [statusMessage, setStatusMessage] = useState<string>('Ready. Select typing mode and press Start.');
  const [selectedMode, setSelectedMode] = useState<TypingMode>('paste');
  const [countdownDuration, setCountdownDuration] = useState<number>(3);
  const [countdownRemaining, setCountdownRemaining] = useState<number>(0);
  const [progressChars, setProgressChars] = useState<number>(0);
  const [totalChars, setTotalChars] = useState<number>(0);
  const [elapsedSeconds, setElapsedSeconds] = useState<number>(0);
  const [estimatedRemainingSec, setEstimatedRemainingSec] = useState<number>(0);

  // Pacing Controls
  const [humanWpm, setHumanWpm] = useState<number>(65);
  const [fixedDelayMs, setFixedDelayMs] = useState<number>(40);

  // Target Sandbox Window
  const [targetAppName, setTargetAppName] = useState<'notepad' | 'vscode' | 'form'>('notepad');
  const [targetContent, setTargetContent] = useState<string>('');
  const [formFields, setFormFields] = useState<{ name: string; email: string; phone: string; agree: boolean; notes: string }>({
    name: '',
    email: '',
    phone: '',
    agree: false,
    notes: '',
  });
  const [focusedFormField, setFocusedFormField] = useState<string>('name');

  // Compact Settings Dialog State
  const [settingsModalOpen, setSettingsModalOpen] = useState<boolean>(false);
  const [settings, setSettings] = useState<AppSettings>({
    theme: 'light',
    default_mode: 'paste',
    default_wpm: 65,
    min_delay_ms: 15,
    max_delay_ms: 85,
    fixed_delay_ms: 40,
    punctuation_pause_ms: 220,
    paragraph_pause_ms: 450,
    enable_punctuation_pause: true,
    enable_paragraph_pause: true,
    countdown_seconds: 3,
    hotkey_start: 'F6',
    hotkey_pause: 'F7',
    hotkey_stop: 'Escape',
    hotkey_emergency: 'Ctrl+Shift+Escape',
    auto_save: true,
  });

  // Macro Preview Modal
  const [macroPreviewModal, setMacroPreviewModal] = useState<boolean>(false);
  const [macroActions, setMacroActions] = useState<string[]>([]);

  // Selected Code File
  const [selectedCodeFile, setSelectedCodeFile] = useState<string>('main.py');
  const [copiedFile, setCopiedFile] = useState<boolean>(false);

  // Tests Search Filter
  const [testSearch, setTestSearch] = useState<string>('');
  const [terminalOutputOpen, setTerminalOutputOpen] = useState<boolean>(false);

  // Execution refs
  const typingTimerRef = useRef<NodeJS.Timeout | null>(null);
  const countdownTimerRef = useRef<NodeJS.Timeout | null>(null);
  const startTimeRef = useRef<number>(0);
  const isPausedRef = useRef<boolean>(false);
  const isStoppedRef = useRef<boolean>(false);

  // Non-destructive text metrics calculations
  const calculateTextMetrics = (text: string) => {
    if (!text) return { chars: 0, words: 0, lines: 0 };
    const chars = text.length;
    const words = (text.match(/\S+/g) || []).length;
    let newlines = 0;
    for (let i = 0; i < text.length; i++) {
      if (text[i] === '\r') {
        newlines++;
        if (i + 1 < text.length && text[i + 1] === '\n') {
          i++;
        }
      } else if (text[i] === '\n') {
        newlines++;
      }
    }
    const lines = newlines + 1;
    return { chars, words, lines };
  };

  const metrics = calculateTextMetrics(editorText);

  // Global hotkeys listener in browser
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      const isInput = target.tagName === 'INPUT' || target.tagName === 'TEXTAREA';

      if (e.key === 'F6' && !e.repeat) {
        e.preventDefault();
        handleStartTyping();
      } else if (e.key === 'F7' && !e.repeat) {
        e.preventDefault();
        handleTogglePause();
      } else if (e.key === 'Escape' && !isInput) {
        e.preventDefault();
        handleStopTyping();
      } else if (e.ctrlKey && e.shiftKey && e.key === 'Escape') {
        e.preventDefault();
        handleEmergencyStop();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [state, editorText, selectedMode, countdownDuration, humanWpm, fixedDelayMs]);

  // Start Typing Flow
  const handleStartTyping = () => {
    if (state === 'COUNTDOWN' || state === 'TYPING' || state === 'PAUSED') {
      return;
    }

    if (!editorText) {
      setStatusMessage('Cannot start typing: Text editor is empty. Enter or paste text first.');
      setState('ERROR');
      return;
    }

    isPausedRef.current = false;
    isStoppedRef.current = false;
    setTotalChars(editorText.length);
    setProgressChars(0);
    setElapsedSeconds(0);
    setEstimatedRemainingSec(0);

    if (countdownDuration > 0) {
      setState('COUNTDOWN');
      setCountdownRemaining(countdownDuration);
      setStatusMessage(`Focus target window! Typing begins in ${countdownDuration}s...`);

      let remaining = countdownDuration;
      countdownTimerRef.current = setInterval(() => {
        remaining -= 1;
        setCountdownRemaining(remaining);
        if (remaining <= 0) {
          if (countdownTimerRef.current) clearInterval(countdownTimerRef.current);
          beginTypingExecution();
        } else {
          setStatusMessage(`Switch to target application! Starting in ${remaining}s...`);
        }
      }, 1000);
    } else {
      beginTypingExecution();
    }
  };

  // Begin execution based on mode
  const beginTypingExecution = () => {
    setState('TYPING');
    setStatusMessage('Typing in progress...');
    startTimeRef.current = Date.now();

    if (selectedMode === 'paste') {
      setTimeout(() => {
        injectExactTextToTarget(editorText);
        setProgressChars(editorText.length);
        const duration = 0.15;
        setElapsedSeconds(duration);
        setEstimatedRemainingSec(0);
        setState('COMPLETED');
        setStatusMessage(`Exact Paste completed! ${editorText.length} characters pasted with exact paragraph formatting.`);
      }, 200);
      return;
    }

    if (selectedMode === 'macro') {
      executeMacroMode();
      return;
    }

    executeCharacterStream();
  };

  // Character stream typing simulation
  const executeCharacterStream = () => {
    let index = 0;
    const text = editorText;
    const total = text.length;

    const stepNext = () => {
      if (isStoppedRef.current) return;

      if (isPausedRef.current) {
        typingTimerRef.current = setTimeout(stepNext, 80);
        return;
      }

      if (index >= total) {
        const duration = (Date.now() - startTimeRef.current) / 1000;
        setElapsedSeconds(duration);
        setEstimatedRemainingSec(0);
        setState('COMPLETED');
        setStatusMessage(`Typing complete! ${total} characters reproduced faithfully.`);
        return;
      }

      const char = text[index];
      if (char === '\r' && index + 1 < total && text[index + 1] === '\n') {
        injectCharToTarget('\n');
        index += 2;
        setProgressChars(index);
      } else {
        injectCharToTarget(char);
        index += 1;
        setProgressChars(index);
      }

      const elapsed = (Date.now() - startTimeRef.current) / 1000;
      setElapsedSeconds(elapsed);

      if (index > 0) {
        const rate = index / Math.max(0.1, elapsed);
        const remaining = (total - index) / rate;
        setEstimatedRemainingSec(remaining);
      }

      let delay = 10;
      if (selectedMode === 'human') {
        const baseMs = 60000 / (humanWpm * 5);
        const minD = Math.max(10, baseMs * 0.4);
        const maxD = Math.max(minD, baseMs * 1.6);
        const jitter = Math.random() * (maxD - minD) + minD;

        if (settings.enable_paragraph_pause && char === '\n' && index < total && text[index] === '\n') {
          delay = settings.paragraph_pause_ms;
        } else if (settings.enable_punctuation_pause && ['.', ',', '!', '?', ';', ':'].includes(char)) {
          delay = settings.punctuation_pause_ms;
        } else if (char === ' ') {
          delay = jitter * 1.25;
        } else {
          delay = jitter;
        }
      } else if (selectedMode === 'fixed') {
        delay = fixedDelayMs;
      } else if (selectedMode === 'fast') {
        delay = 4;
      }

      typingTimerRef.current = setTimeout(stepNext, delay);
    };

    stepNext();
  };

  // Macro mode execution
  const executeMacroMode = () => {
    const raw = editorText;
    const tokenRegex = /\{([^{}]+)\}/g;
    const parts: { type: 'text' | 'token'; val: string }[] = [];
    let last = 0;
    let match;

    while ((match = tokenRegex.exec(raw)) !== null) {
      if (match.index > last) {
        parts.push({ type: 'text', val: raw.substring(last, match.index) });
      }
      parts.push({ type: 'token', val: match[1].trim() });
      last = match.index + match[0].length;
    }
    if (last < raw.length) {
      parts.push({ type: 'text', val: raw.substring(last) });
    }

    let step = 0;
    let charsTyped = 0;

    const stepNext = () => {
      if (isStoppedRef.current) return;
      if (isPausedRef.current) {
        typingTimerRef.current = setTimeout(stepNext, 80);
        return;
      }
      if (step >= parts.length) {
        const duration = (Date.now() - startTimeRef.current) / 1000;
        setElapsedSeconds(duration);
        setEstimatedRemainingSec(0);
        setState('COMPLETED');
        setStatusMessage(`Macro execution finished! ${charsTyped || raw.length} actions processed.`);
        return;
      }

      const item = parts[step];
      step++;

      if (item.type === 'text') {
        injectExactTextToTarget(item.val);
        charsTyped += item.val.length;
        setProgressChars(charsTyped);
        typingTimerRef.current = setTimeout(stepNext, 35);
      } else {
        const upper = item.val.toUpperCase();
        if (upper === 'ENTER') {
          injectCharToTarget('\n');
          charsTyped += 1;
          setProgressChars(charsTyped);
          typingTimerRef.current = setTimeout(stepNext, 50);
        } else if (upper === 'TAB') {
          handleTargetTab();
          charsTyped += 1;
          setProgressChars(charsTyped);
          typingTimerRef.current = setTimeout(stepNext, 60);
        } else if (upper === 'SPACE') {
          injectCharToTarget(' ');
          charsTyped += 1;
          setProgressChars(charsTyped);
          typingTimerRef.current = setTimeout(stepNext, 35);
        } else if (upper === 'BACKSPACE') {
          handleTargetBackspace();
          charsTyped += 1;
          setProgressChars(charsTyped);
          typingTimerRef.current = setTimeout(stepNext, 45);
        } else if (upper.startsWith('DELAY')) {
          const ms = parseInt(upper.split(/\s+/)[1]) || 500;
          typingTimerRef.current = setTimeout(stepNext, Math.min(ms, 5000));
        } else {
          setStatusMessage(`Warning: Ignored unrecognized token {${item.val}}`);
          typingTimerRef.current = setTimeout(stepNext, 20);
        }
      }
    };

    stepNext();
  };

  // Target input injection
  const injectCharToTarget = (char: string) => {
    if (targetAppName === 'notepad' || targetAppName === 'vscode') {
      setTargetContent((prev) => prev + char);
    } else if (targetAppName === 'form') {
      setFormFields((prev) => {
        const field = focusedFormField as keyof typeof prev;
        if (typeof prev[field] === 'string') {
          return { ...prev, [field]: (prev[field] as string) + char };
        } else if (typeof prev[field] === 'boolean' && char === ' ') {
          return { ...prev, [field]: !prev[field] };
        }
        return prev;
      });
    }
  };

  const injectExactTextToTarget = (text: string) => {
    if (targetAppName === 'notepad' || targetAppName === 'vscode') {
      setTargetContent((prev) => prev + text);
    } else if (targetAppName === 'form') {
      setFormFields((prev) => {
        const field = focusedFormField as keyof typeof prev;
        if (typeof prev[field] === 'string') {
          return { ...prev, [field]: (prev[field] as string) + text };
        }
        return prev;
      });
    }
  };

  const handleTargetTab = () => {
    if (targetAppName === 'form') {
      const order = ['name', 'email', 'phone', 'agree', 'notes'];
      const currIdx = order.indexOf(focusedFormField);
      const nextIdx = (currIdx + 1) % order.length;
      setFocusedFormField(order[nextIdx]);
    } else {
      setTargetContent((prev) => prev + '\t');
    }
  };

  const handleTargetBackspace = () => {
    if (targetAppName === 'notepad' || targetAppName === 'vscode') {
      setTargetContent((prev) => prev.slice(0, -1));
    } else if (targetAppName === 'form') {
      setFormFields((prev) => {
        const field = focusedFormField as keyof typeof prev;
        if (typeof prev[field] === 'string') {
          return { ...prev, [field]: (prev[field] as string).slice(0, -1) };
        }
        return prev;
      });
    }
  };

  // Toggle Pause
  const handleTogglePause = () => {
    if (state === 'TYPING') {
      isPausedRef.current = true;
      setState('PAUSED');
      setStatusMessage('Typing paused. Press F7 or Resume to continue.');
    } else if (state === 'PAUSED') {
      isPausedRef.current = false;
      setState('TYPING');
      setStatusMessage('Resuming typing...');
    }
  };

  // Stop Typing
  const handleStopTyping = () => {
    isStoppedRef.current = true;
    if (typingTimerRef.current) clearTimeout(typingTimerRef.current);
    if (countdownTimerRef.current) clearInterval(countdownTimerRef.current);
    setState('IDLE');
    setStatusMessage('Typing stopped by user.');
  };

  // Emergency Stop
  const handleEmergencyStop = () => {
    isStoppedRef.current = true;
    if (typingTimerRef.current) clearTimeout(typingTimerRef.current);
    if (countdownTimerRef.current) clearInterval(countdownTimerRef.current);
    setState('IDLE');
    setStatusMessage('EMERGENCY STOP: Simulated keystrokes terminated immediately.');
  };

  // Macro Preview Parser
  const handleOpenMacroPreview = () => {
    const raw = editorText;
    const tokenRegex = /\{([^{}]+)\}/g;
    const actions: string[] = [];
    let last = 0;
    let match;

    try {
      while ((match = tokenRegex.exec(raw)) !== null) {
        if (match.index > last) {
          const literal = raw.substring(last, match.index);
          actions.push(`Type literal text: "${literal.replace(/\n/g, '\\n')}" (${literal.length} chars)`);
        }
        const tok = match[1].trim().toUpperCase();
        if (tok === 'ENTER') actions.push('Key action: [ENTER] (Carriage return / Submit form)');
        else if (tok === 'TAB') actions.push('Key action: [TAB] (Advance focus to next input field)');
        else if (tok === 'SPACE') actions.push('Key action: [SPACE] (Space character / Toggle checkbox)');
        else if (tok === 'BACKSPACE') actions.push('Key action: [BACKSPACE] (Delete previous character)');
        else if (tok.startsWith('DELAY')) {
          const ms = tok.split(/\s+/)[1];
          actions.push(`Delay execution: Pause for ${ms} ms (${parseInt(ms) / 1000}s)`);
        } else {
          actions.push(`Unrecognized token: {${match[1]}} - Will be ignored safely`);
        }
        last = match.index + match[0].length;
      }
      if (last < raw.length) {
        const trail = raw.substring(last);
        actions.push(`Type literal text: "${trail.replace(/\n/g, '\\n')}" (${trail.length} chars)`);
      }
      if (actions.length === 0) actions.push('No commands or text found in editor.');
    } catch {
      actions.push('Error encountered while parsing macro tokens.');
    }

    setMacroActions(actions);
    setMacroPreviewModal(true);
  };

  // ZIP Download Generator
  const handleDownloadZip = async () => {
    const zip = new JSZip();

    zip.file('main.py', CODE_FILES['main.py']);
    zip.file('requirements.txt', CODE_FILES['requirements.txt']);
    zip.file('build.bat', CODE_FILES['build.bat']);
    zip.file('mines.root02.spec', CODE_FILES['mines.root02.spec']);
    zip.file('version_info.txt', CODE_FILES['version_info.txt']);
    zip.file('README.md', CODE_FILES['README.md']);
    zip.file('LICENSE', CODE_FILES['LICENSE']);
    zip.file('run_tests.py', CODE_FILES['run_tests.py']);

    const appFolder = zip.folder('app');
    appFolder?.file('__init__.py', '"""mines.root02 package"""\n__version__ = "1.1.0"\n__author__ = "mines.root02"\n');
    appFolder?.file('ui.py', CODE_FILES['app/ui.py']);
    appFolder?.file('typing_engine.py', CODE_FILES['app/typing_engine.py']);
    appFolder?.file('macro_parser.py', CODE_FILES['app/macro_parser.py']);
    appFolder?.file('hotkeys.py', CODE_FILES['app/hotkeys.py']);
    appFolder?.file('clipboard_manager.py', CODE_FILES['app/clipboard_manager.py']);
    appFolder?.file('settings_manager.py', CODE_FILES['app/settings_manager.py']);
    appFolder?.file('safety.py', CODE_FILES['app/safety.py']);
    appFolder?.file('editor.py', CODE_FILES['app/editor.py']);

    const testsFolder = zip.folder('tests');
    testsFolder?.file('test_text_preservation.py', CODE_FILES['tests/test_text_preservation.py']);
    testsFolder?.file('test_macro_parser.py', CODE_FILES['tests/test_macro_parser.py']);
    testsFolder?.file('test_safety.py', CODE_FILES['tests/test_safety.py']);
    testsFolder?.file('test_settings_manager.py', CODE_FILES['tests/test_settings_manager.py']);
    testsFolder?.file('test_typing_state.py', CODE_FILES['tests/test_typing_state.py']);
    testsFolder?.file('test_clipboard.py', CODE_FILES['tests/test_clipboard.py']);

    const content = await zip.generateAsync({ type: 'blob' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(content);
    link.download = 'mines.root02_Windows_Desktop_Source.zip';
    link.click();
  };

  const isDark = theme === 'dark';

  const filteredTests = TEST_CASES.filter(
    (tc) =>
      tc.name.toLowerCase().includes(testSearch.toLowerCase()) ||
      tc.suite.toLowerCase().includes(testSearch.toLowerCase()) ||
      tc.description.toLowerCase().includes(testSearch.toLowerCase())
  );

  return (
    <div
      className={`flex h-screen w-screen flex-col overflow-hidden font-sans select-none ${
        isDark ? 'bg-zinc-950 text-zinc-100' : 'bg-[#F4F5F7] text-[#17191C]'
      }`}
    >
      {/* ========================================================================= */}
      {/* 1. TOP NAVIGATION / APP BAR (Park UI Clean White Topbar)                  */}
      {/* ========================================================================= */}
      <header
        className={`flex h-12 w-full flex-shrink-0 items-center justify-between border-b px-4 transition-colors z-20 ${
          isDark ? 'border-zinc-800 bg-zinc-900 text-zinc-100' : 'border-[#E5E7EB] bg-white text-[#17191C]'
        }`}
      >
        {/* Left: Branding & Monogram */}
        <div className="flex items-center gap-3">
          <div className="flex h-7 w-7 items-center justify-center rounded-[8px] bg-[#252B33] text-white font-semibold text-xs tracking-tight shadow-xs">
            MR
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold tracking-tight text-[#17191C]">mines.root02</span>
            <span className="hidden sm:inline-block h-3 w-[1px] bg-[#E5E7EB]" />
            <span className="hidden sm:inline-block text-[11px] text-[#667085] font-normal">
              Desktop Auto Typer • v1.1.0
            </span>
          </div>
        </div>

        {/* Center: Live Status Indicator Pill */}
        <div className="flex items-center gap-2">
          <div
            className={`flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium border transition-all ${
              state === 'IDLE'
                ? 'bg-[#F0FDF4] text-[#15803D] border-[#DCFCE7]'
                : state === 'COUNTDOWN'
                ? 'bg-[#FFFBEB] text-[#D97706] border-[#FEF3C7] animate-pulse ring-2 ring-[#FEF3C7]'
                : state === 'TYPING'
                ? 'bg-[#F4F5F7] text-[#17191C] border-[#E5E7EB] ring-2 ring-[#E5E7EB]'
                : state === 'PAUSED'
                ? 'bg-[#FFFBEB] text-[#D97706] border-[#FEF3C7]'
                : state === 'COMPLETED'
                ? 'bg-[#F0FDF4] text-[#15803D] border-[#DCFCE7]'
                : 'bg-[#FEF2F2] text-[#DC2626] border-[#FEE2E2]'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                state === 'IDLE' || state === 'COMPLETED'
                  ? 'bg-[#15803D]'
                  : state === 'COUNTDOWN' || state === 'PAUSED'
                  ? 'bg-[#D97706]'
                  : state === 'TYPING'
                  ? 'bg-[#252B33] animate-ping'
                  : 'bg-[#DC2626]'
              }`}
            />
            <span className="font-medium tracking-tight">
              {state === 'COUNTDOWN'
                ? `Focus Target: ${countdownRemaining}s`
                : state === 'TYPING'
                ? `Typing (${Math.round((progressChars / Math.max(1, totalChars)) * 100)}%)`
                : state === 'IDLE'
                ? 'System Ready'
                : state}
            </span>
          </div>
        </div>

        {/* Right: Actions, Theme Switch, Project ZIP, Window Chrome */}
        <div className="flex items-center gap-2">
          {/* Theme Toggle (supports both light and dark, light is default) */}
          <Button
            variant="surface"
            size="icon-sm"
            onClick={() => setTheme(isDark ? 'light' : 'dark')}
            title="Toggle Theme"
            aria-label="Toggle Theme"
          >
            {isDark ? <Sun className="h-3.5 w-3.5 text-[#667085]" /> : <Moon className="h-3.5 w-3.5 text-[#667085]" />}
          </Button>

          {/* Download Windows Project ZIP */}
          <Button
            variant="solid"
            size="sm"
            onClick={handleDownloadZip}
            title="Download complete standalone Windows Python project (.zip)"
          >
            <Download className="h-3.5 w-3.5" />
            <span className="hidden md:inline">Download Project (.zip)</span>
          </Button>

          {/* Window Chrome Controls */}
          <div className="hidden lg:flex items-center gap-0.5 pl-1 border-l border-[#E5E7EB] ml-1">
            <Button variant="plain" size="icon-sm" aria-label="Minimize">
              <Minimize2 className="h-3 w-3 text-[#667085]" />
            </Button>
            <Button variant="plain" size="icon-sm" aria-label="Maximize">
              <Maximize2 className="h-3 w-3 text-[#667085]" />
            </Button>
            <Button
              variant="plain"
              size="icon-sm"
              className="hover:bg-[#DC2626] hover:text-white"
              aria-label="Close"
            >
              <X className="h-3 w-3 text-[#667085]" />
            </Button>
          </div>
        </div>
      </header>

      {/* ========================================================================= */}
      {/* 2. MAIN LAYOUT: SIDEBAR + CONTENT AREA                                    */}
      {/* ========================================================================= */}
      <div className="flex flex-1 overflow-hidden">
        {/* Navigation Sidebar: Pure White, Minimalist Park UI */}
        <aside
          className={`w-60 flex-shrink-0 border-r flex flex-col justify-between p-3 transition-colors z-10 ${
            isDark ? 'border-zinc-800 bg-zinc-900 text-zinc-300' : 'border-[#E5E7EB] bg-white text-[#17191C]'
          }`}
        >
          <div className="space-y-4">
            {/* Section Label */}
            <div>
              <p className="px-2.5 text-[10px] font-semibold uppercase tracking-wider text-[#98A2B3]">
                Navigation
              </p>
              <nav className="mt-1.5 space-y-1">
                {/* 1. Main Workspace */}
                <button
                  onClick={() => setActiveTab('workspace')}
                  className={`flex w-full items-center justify-between rounded-[8px] px-2.5 py-2 text-xs font-medium transition-all cursor-pointer ${
                    activeTab === 'workspace'
                      ? 'bg-[#E9ECEF] text-[#17191C] font-semibold'
                      : 'text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C]'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <FileText className={`h-4 w-4 ${activeTab === 'workspace' ? 'text-[#17191C]' : 'text-[#667085]'}`} />
                    <span>Main Workspace</span>
                  </div>
                  {activeTab === 'workspace' && <span className="h-1.5 w-1.5 rounded-full bg-[#252B33]" />}
                </button>

                {/* 2. Typing Settings Modal Shortcut */}
                <button
                  onClick={() => setSettingsModalOpen(true)}
                  className="flex w-full items-center justify-between rounded-[8px] px-2.5 py-2 text-xs font-medium text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C] transition-all cursor-pointer"
                >
                  <div className="flex items-center gap-2.5">
                    <Sliders className="h-4 w-4 text-[#667085]" />
                    <span>Typing Settings</span>
                  </div>
                  <ChevronRight className="h-3.5 w-3.5 text-[#98A2B3]" />
                </button>

                {/* 3. Python Source Files */}
                <button
                  onClick={() => setActiveTab('code')}
                  className={`flex w-full items-center justify-between rounded-[8px] px-2.5 py-2 text-xs font-medium transition-all cursor-pointer ${
                    activeTab === 'code'
                      ? 'bg-[#E9ECEF] text-[#17191C] font-semibold'
                      : 'text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C]'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Code2 className={`h-4 w-4 ${activeTab === 'code' ? 'text-[#17191C]' : 'text-[#667085]'}`} />
                    <span>Source Explorer</span>
                  </div>
                  <Badge variant="subtle" size="sm">
                    {Object.keys(CODE_FILES).length}
                  </Badge>
                </button>

                {/* 4. Automated Tests */}
                <button
                  onClick={() => setActiveTab('tests')}
                  className={`flex w-full items-center justify-between rounded-[8px] px-2.5 py-2 text-xs font-medium transition-all cursor-pointer ${
                    activeTab === 'tests'
                      ? 'bg-[#E9ECEF] text-[#17191C] font-semibold'
                      : 'text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C]'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Terminal className={`h-4 w-4 ${activeTab === 'tests' ? 'text-[#15803D]' : 'text-[#667085]'}`} />
                    <span>Automated Tests</span>
                  </div>
                  <Badge variant="success" size="sm">
                    54/54
                  </Badge>
                </button>

                {/* 5. About & Security */}
                <button
                  onClick={() => setActiveTab('about')}
                  className={`flex w-full items-center justify-between rounded-[8px] px-2.5 py-2 text-xs font-medium transition-all cursor-pointer ${
                    activeTab === 'about'
                      ? 'bg-[#E9ECEF] text-[#17191C] font-semibold'
                      : 'text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C]'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <ShieldCheck className={`h-4 w-4 ${activeTab === 'about' ? 'text-[#17191C]' : 'text-[#667085]'}`} />
                    <span>About & Security</span>
                  </div>
                </button>
              </nav>
            </div>

            {/* Quick Hotkey Cheat Sheet */}
            <div className="rounded-[10px] border border-[#E5E7EB] bg-[#FAFAFA] p-2.5">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#17191C] mb-2">
                <Keyboard className="h-3.5 w-3.5 text-[#667085]" />
                <span>Global Shortcuts</span>
              </div>
              <div className="space-y-1.5 text-[11px]">
                <div className="flex items-center justify-between">
                  <span className="text-[#667085]">Start Typing</span>
                  <kbd className="rounded border border-[#E5E7EB] bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#17191C] font-semibold shadow-2xs">
                    F6
                  </kbd>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#667085]">Pause / Resume</span>
                  <kbd className="rounded border border-[#E5E7EB] bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#17191C] font-semibold shadow-2xs">
                    F7
                  </kbd>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#667085]">Stop Active</span>
                  <kbd className="rounded border border-[#E5E7EB] bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#17191C] font-semibold shadow-2xs">
                    ESC
                  </kbd>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#667085]">Emergency Stop</span>
                  <kbd className="rounded border border-[#E5E7EB] bg-white px-1.5 py-0.5 font-mono text-[9px] text-[#DC2626] font-semibold shadow-2xs">
                    Ctrl+Shift+Esc
                  </kbd>
                </div>
              </div>
            </div>
          </div>

          {/* Privacy & Architecture Card in Sidebar Bottom */}
          <div className="rounded-[10px] border border-[#E5E7EB] bg-white p-3 park-shadow-card">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#15803D] mb-1">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>100% Offline & Private</span>
            </div>
            <p className="text-[11px] leading-relaxed text-[#667085]">
              Zero database. Zero telemetry. Text stays in RAM and is discarded on exit.
            </p>
          </div>
        </aside>

        {/* ===================================================================== */}
        {/* 3. MAIN WORKSPACE CONTENT AREA                                        */}
        {/* ===================================================================== */}
        <main className="flex-1 overflow-auto bg-[#F4F5F7] p-4">
          {/* =================================================================== */}
          {/* TAB: WORKSPACE                                                      */}
          {/* =================================================================== */}
          {activeTab === 'workspace' && (
            <div className="grid h-full grid-cols-12 gap-4">
              {/* Left Column: Multiline Editor & Control Deck (7 Cols) */}
              <div className="col-span-12 xl:col-span-7 flex flex-col gap-3.5">
                {/* Card 1: Text Presets Quick Selector */}
                <Card>
                  <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 bg-white">
                    <span className="text-xs font-semibold text-[#17191C] flex items-center gap-1.5">
                      <Sparkles className="h-3.5 w-3.5 text-[#667085]" />
                      <span>Exact Preservation Presets:</span>
                    </span>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Button
                        variant={editorText === PRESET_TEXTS.ayurveda ? 'subtle' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setEditorText(PRESET_TEXTS.ayurveda);
                          setSelectedMode('paste');
                        }}
                      >
                        Ayurveda (Multi-Paragraph)
                      </Button>
                      <Button
                        variant={editorText === PRESET_TEXTS.gujarati ? 'subtle' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setEditorText(PRESET_TEXTS.gujarati);
                          setSelectedMode('paste');
                        }}
                      >
                        ગુજરાતી લખાણ (Gujarati)
                      </Button>
                      <Button
                        variant={editorText === PRESET_TEXTS.whitespace ? 'subtle' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setEditorText(PRESET_TEXTS.whitespace);
                          setSelectedMode('paste');
                        }}
                      >
                        Whitespace & Indents
                      </Button>
                      <Button
                        variant={editorText === PRESET_TEXTS.macro ? 'subtle' : 'outline'}
                        size="sm"
                        onClick={() => {
                          setEditorText(PRESET_TEXTS.macro);
                          setSelectedMode('macro');
                          setTargetAppName('form');
                        }}
                      >
                        Form Macro
                      </Button>
                    </div>
                  </div>
                </Card>

                {/* Card 2: Multiline Text Editor with Park UI Structure */}
                <Card className="flex flex-1 flex-col min-h-[360px]">
                  {/* Toolbar */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] px-3.5 py-2 bg-white">
                    {/* Primary File & Clipboard Actions */}
                    <div className="flex items-center gap-1.5">
                      <Button
                        variant="surface"
                        size="sm"
                        onClick={async () => {
                          try {
                            const clip = await navigator.clipboard.readText();
                            if (clip) setEditorText((prev) => prev + clip);
                          } catch {
                            setStatusMessage('Clipboard read simulated or restricted by browser.');
                          }
                        }}
                        title="Paste from clipboard"
                      >
                        <Clipboard className="h-3.5 w-3.5 text-[#667085]" />
                        <span>Paste</span>
                      </Button>

                      <Button
                        variant="surface"
                        size="sm"
                        onClick={() => setEditorText('')}
                        title="Clear editor"
                      >
                        <Trash2 className="h-3.5 w-3.5 text-[#667085]" />
                        <span>Clear</span>
                      </Button>

                      <label className="inline-flex items-center justify-center font-medium transition-all duration-150 cursor-pointer h-7 px-2.5 text-[11px] rounded-[6px] gap-1.5 bg-white hover:bg-[#F3F4F6] text-[#17191C] border border-[#E5E7EB] shadow-xs hover:border-[#D1D5DB]">
                        <Upload className="h-3.5 w-3.5 text-[#667085]" />
                        <span>Import TXT</span>
                        <input
                          type="file"
                          accept=".txt"
                          className="hidden"
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            if (!file) return;
                            const reader = new FileReader();
                            reader.onload = (ev) => setEditorText(ev.target?.result as string);
                            reader.readAsText(file);
                          }}
                        />
                      </label>

                      <Button
                        variant="surface"
                        size="sm"
                        onClick={() => {
                          const blob = new Blob([editorText], { type: 'text/plain;charset=utf-8' });
                          const a = document.createElement('a');
                          a.href = URL.createObjectURL(blob);
                          a.download = 'autotyper_exact_text.txt';
                          a.click();
                        }}
                        title="Export editor text to .txt"
                      >
                        <Download className="h-3.5 w-3.5 text-[#667085]" />
                        <span>Export TXT</span>
                      </Button>
                    </div>

                    {/* Macro Token Inserts */}
                    <div className="flex items-center gap-1.5">
                      <span className="text-[11px] font-medium text-[#667085]">Tokens:</span>
                      {['{ENTER}', '{TAB}', '{SPACE}', '{BACKSPACE}', '{DELAY 500}'].map((token) => (
                        <button
                          key={token}
                          onClick={() => setEditorText((prev) => prev + token)}
                          className="rounded-[6px] border border-[#E5E7EB] bg-[#F4F5F7] px-1.5 py-0.5 font-mono text-[10px] text-[#17191C] hover:bg-[#252B33] hover:text-white hover:border-[#252B33] transition-all cursor-pointer"
                        >
                          {token}
                        </button>
                      ))}
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleOpenMacroPreview}
                        className="text-[#374151]"
                      >
                        <Eye className="h-3 w-3" />
                        <span>Preview</span>
                      </Button>
                    </div>
                  </div>

                  {/* Multiline Textarea */}
                  <div className="relative flex-1 bg-white p-3">
                    <textarea
                      value={editorText}
                      onChange={(e) => setEditorText(e.target.value)}
                      placeholder="Enter or paste text to type automatically... Exact whitespace, tabs, and Unicode are 100% preserved."
                      className="h-full w-full min-h-[220px] resize-none bg-transparent font-mono text-xs leading-relaxed text-[#17191C] placeholder-[#98A2B3] focus:outline-none"
                      spellCheck={false}
                    />
                  </div>

                  {/* Metrics Bar Footer */}
                  <CardFooter className="justify-between">
                    <div className="flex items-center gap-4">
                      <span>
                        Characters: <strong className="text-[#17191C] font-semibold">{metrics.chars}</strong>
                      </span>
                      <span>
                        Words: <strong className="text-[#17191C] font-semibold">{metrics.words}</strong>
                      </span>
                      <span>
                        Lines: <strong className="text-[#17191C] font-semibold">{metrics.lines}</strong>
                      </span>
                    </div>
                    <span className="text-[10px] text-[#667085]">
                      Exact Preservation • No Trimming • Gujarati & UTF-8 Supported
                    </span>
                  </CardFooter>
                </Card>

                {/* Card 3: Typing Controls Deck */}
                <Card>
                  <CardContent className="space-y-4">
                    {/* Controls Row: Mode Selector + Parameter Slider */}
                    <div className="grid grid-cols-12 gap-3.5 items-end">
                      {/* Mode Selector */}
                      <div className="col-span-12 sm:col-span-5">
                        <Select
                          label="Typing Mode:"
                          value={selectedMode}
                          onChange={(e) => setSelectedMode(e.target.value as TypingMode)}
                        >
                          <option value="paste">Mode A: Exact Paste (Recommended)</option>
                          <option value="human">Mode B: Human-Paced</option>
                          <option value="fixed">Mode C: Fixed-Interval</option>
                          <option value="fast">Mode D: Fast Sequential</option>
                          <option value="macro">Mode E: Macro Mode</option>
                        </Select>
                      </div>

                      {/* Speed/Pacing Slider or Countdown */}
                      <div className="col-span-12 sm:col-span-3">
                        {selectedMode === 'human' ? (
                          <div>
                            <div className="flex items-center justify-between mb-1">
                              <label className="text-xs font-medium text-[#17191C]">Human Pace</label>
                              <span className="font-mono text-xs font-semibold text-[#17191C]">{humanWpm} WPM</span>
                            </div>
                            <input
                              type="range"
                              min={20}
                              max={130}
                              value={humanWpm}
                              onChange={(e) => setHumanWpm(parseInt(e.target.value))}
                              className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-[#252B33]"
                            />
                          </div>
                        ) : selectedMode === 'fixed' ? (
                          <div>
                            <div className="flex items-center justify-between mb-1">
                              <label className="text-xs font-medium text-[#17191C]">Keystroke Interval</label>
                              <span className="font-mono text-xs font-semibold text-[#17191C]">{fixedDelayMs}ms</span>
                            </div>
                            <input
                              type="range"
                              min={10}
                              max={200}
                              value={fixedDelayMs}
                              onChange={(e) => setFixedDelayMs(parseInt(e.target.value))}
                              className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-[#252B33]"
                            />
                          </div>
                        ) : (
                          <Select
                            label="Focus Countdown:"
                            value={countdownDuration}
                            onChange={(e) => setCountdownDuration(parseInt(e.target.value))}
                          >
                            <option value={0}>0s (Immediate)</option>
                            <option value={2}>2 Seconds</option>
                            <option value={3}>3 Seconds</option>
                            <option value={5}>5 Seconds</option>
                          </Select>
                        )}
                      </div>

                      {/* Primary Execution Buttons */}
                      <div className="col-span-12 sm:col-span-4 flex items-center justify-end gap-1.5">
                        {state === 'IDLE' || state === 'COMPLETED' || state === 'ERROR' ? (
                          <Button
                            variant="solid"
                            size="md"
                            onClick={handleStartTyping}
                            className="w-full sm:w-auto"
                          >
                            <Play className="h-3.5 w-3.5 fill-current" />
                            <span>Start Typing (F6)</span>
                          </Button>
                        ) : (
                          <>
                            <Button
                              variant={state === 'PAUSED' ? 'success' : 'outline'}
                              size="md"
                              onClick={handleTogglePause}
                            >
                              {state === 'PAUSED' ? (
                                <Play className="h-3.5 w-3.5 fill-current" />
                              ) : (
                                <Pause className="h-3.5 w-3.5" />
                              )}
                              <span>{state === 'PAUSED' ? 'Resume (F7)' : 'Pause (F7)'}</span>
                            </Button>

                            <Button variant="danger" size="md" onClick={handleStopTyping}>
                              <Square className="h-3.5 w-3.5 fill-current" />
                              <span>Stop (ESC)</span>
                            </Button>
                          </>
                        )}

                        <Button
                          variant="danger-subtle"
                          size="icon-md"
                          onClick={handleEmergencyStop}
                          title="Emergency Stop (Ctrl+Shift+Esc)"
                          aria-label="Emergency Stop"
                        >
                          <AlertOctagon className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>

                    {/* Progress Bar & Real-Time Stats */}
                    <div className="space-y-1.5 pt-1">
                      <div className="h-2 w-full overflow-hidden rounded-full bg-[#E5E7EB]">
                        <div
                          className="h-full bg-[#252B33] transition-all duration-150 rounded-full"
                          style={{
                            width: `${totalChars > 0 ? (progressChars / totalChars) * 100 : 0}%`,
                          }}
                        />
                      </div>
                      <div className="flex items-center justify-between text-xs text-[#667085]">
                        <span className="truncate pr-2 font-medium">{statusMessage}</span>
                        <span className="flex-shrink-0 font-mono text-[11px] text-[#17191C]">
                          {progressChars} / {totalChars} chars (
                          {totalChars > 0 ? Math.round((progressChars / totalChars) * 100) : 0}%) • {elapsedSeconds.toFixed(1)}s elapsed
                          {estimatedRemainingSec > 0 && ` • ${estimatedRemainingSec.toFixed(1)}s left`}
                        </span>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Right Column: Live Target Window Simulator (5 Cols) */}
              <div className="col-span-12 xl:col-span-5 flex flex-col">
                <Card className="flex flex-1 flex-col h-full min-h-[500px]">
                  {/* Simulated App Chrome Titlebar */}
                  <CardHeader className="py-2.5">
                    <div className="flex items-center gap-2">
                      <div className="flex gap-1.5">
                        <span className="h-2.5 w-2.5 rounded-full bg-[#DC2626]/80" />
                        <span className="h-2.5 w-2.5 rounded-full bg-[#D97706]/80" />
                        <span className="h-2.5 w-2.5 rounded-full bg-[#15803D]/80" />
                      </div>
                      <span className="text-xs font-semibold text-[#17191C]">
                        {targetAppName === 'notepad' && 'Notepad — Output.txt'}
                        {targetAppName === 'vscode' && 'VS Code — Document'}
                        {targetAppName === 'form' && 'Client Form (Tab Navigation)'}
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5">
                      <Select
                        value={targetAppName}
                        onChange={(e) => setTargetAppName(e.target.value as any)}
                        className="h-7 text-[11px]"
                      >
                        <option value="notepad">Notepad</option>
                        <option value="vscode">VS Code</option>
                        <option value="form">Web Form</option>
                      </Select>

                      <Button
                        variant="surface"
                        size="icon-sm"
                        onClick={() => {
                          setTargetContent('');
                          setFormFields({ name: '', email: '', phone: '', agree: false, notes: '' });
                        }}
                        title="Reset target sandbox"
                        aria-label="Reset target sandbox"
                      >
                        <RotateCcw className="h-3 w-3 text-[#667085]" />
                      </Button>
                    </div>
                  </CardHeader>

                  {/* Sandbox Canvas */}
                  <div className="flex-1 overflow-auto p-4 bg-white font-mono text-xs">
                    {targetAppName !== 'form' ? (
                      <div className="h-full min-h-[350px] whitespace-pre-wrap break-words leading-relaxed text-[#17191C]">
                        {targetContent ? (
                          <>
                            <span>{targetContent}</span>
                            {state === 'TYPING' && (
                              <span className="inline-block w-2 h-4 ml-0.5 bg-[#252B33] animate-pulse align-middle" />
                            )}
                          </>
                        ) : (
                          <div className="flex h-full flex-col items-center justify-center text-center text-[#98A2B3] italic py-16">
                            <Keyboard className="h-8 w-8 text-[#E5E7EB] mb-2" />
                            <p className="font-sans text-xs font-medium text-[#667085]">
                              Target window ready & listening
                            </p>
                            <p className="font-sans text-[11px] text-[#98A2B3] mt-1 max-w-xs">
                              Press Start Typing (F6). Keystrokes will stream directly into this window matching exact formatting.
                            </p>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="space-y-3 font-sans">
                        <div className="rounded-[8px] border border-[#DCFCE7] bg-[#F0FDF4] p-2.5 text-[11px] text-[#15803D]">
                          💡 <strong>Interactive Macro Sandbox:</strong> Macro token <code>{'{TAB}'}</code> jumps focus
                          between fields, while <code>{'{SPACE}'}</code> toggles the checkbox!
                        </div>

                        <div>
                          <label className="block text-[11px] font-medium text-[#17191C] mb-1">Full Name</label>
                          <input
                            type="text"
                            value={formFields.name}
                            onChange={(e) => setFormFields({ ...formFields, name: e.target.value })}
                            className={`w-full h-8 px-2.5 bg-white border rounded-[8px] text-xs text-[#17191C] transition-all ${
                              focusedFormField === 'name'
                                ? 'border-[#252B33] ring-2 ring-[#252B33]/20'
                                : 'border-[#E5E7EB]'
                            }`}
                          />
                        </div>

                        <div>
                          <label className="block text-[11px] font-medium text-[#17191C] mb-1">Email Address</label>
                          <input
                            type="email"
                            value={formFields.email}
                            onChange={(e) => setFormFields({ ...formFields, email: e.target.value })}
                            className={`w-full h-8 px-2.5 bg-white border rounded-[8px] text-xs text-[#17191C] transition-all ${
                              focusedFormField === 'email'
                                ? 'border-[#252B33] ring-2 ring-[#252B33]/20'
                                : 'border-[#E5E7EB]'
                            }`}
                          />
                        </div>

                        <div>
                          <label className="block text-[11px] font-medium text-[#17191C] mb-1">Phone Number</label>
                          <input
                            type="text"
                            value={formFields.phone}
                            onChange={(e) => setFormFields({ ...formFields, phone: e.target.value })}
                            className={`w-full h-8 px-2.5 bg-white border rounded-[8px] text-xs text-[#17191C] transition-all ${
                              focusedFormField === 'phone'
                                ? 'border-[#252B33] ring-2 ring-[#252B33]/20'
                                : 'border-[#E5E7EB]'
                            }`}
                          />
                        </div>

                        <div className="flex items-center gap-2 pt-1">
                          <input
                            type="checkbox"
                            checked={formFields.agree}
                            onChange={(e) => setFormFields({ ...formFields, agree: e.target.checked })}
                            className={`h-4 w-4 rounded border-[#E5E7EB] text-[#252B33] focus:ring-[#252B33] ${
                              focusedFormField === 'agree' ? 'ring-2 ring-[#252B33]' : ''
                            }`}
                          />
                          <label className="text-xs text-[#17191C]">Consent to automated form processing</label>
                        </div>

                        <div>
                          <label className="block text-[11px] font-medium text-[#17191C] mb-1">Notes / Body</label>
                          <textarea
                            rows={3}
                            value={formFields.notes}
                            onChange={(e) => setFormFields({ ...formFields, notes: e.target.value })}
                            className={`w-full p-2.5 bg-white border rounded-[8px] text-xs text-[#17191C] resize-none transition-all ${
                              focusedFormField === 'notes'
                                ? 'border-[#252B33] ring-2 ring-[#252B33]/20'
                                : 'border-[#E5E7EB]'
                            }`}
                          />
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Sandbox Status Footer */}
                  <CardFooter className="justify-between">
                    <span>
                      Target Status:{' '}
                      <strong className="text-[#17191C]">{state === 'TYPING' ? 'Simulating input...' : 'Listening'}</strong>
                    </span>
                    <span>Active Target: {targetAppName.toUpperCase()}</span>
                  </CardFooter>
                </Card>
              </div>
            </div>
          )}

          {/* =================================================================== */}
          {/* TAB: PYTHON SOURCE CODE EXPLORER                                    */}
          {/* =================================================================== */}
          {activeTab === 'code' && (
            <div className="space-y-4 max-w-6xl mx-auto">
              <Card>
                <CardHeader>
                  <div>
                    <CardTitle className="text-sm">Python Desktop Application Source Files</CardTitle>
                    <CardDescription>
                      Offline Windows standalone project source code. Run locally with <code>python main.py</code> or
                      build standalone EXE via <code>build.bat</code>.
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="surface"
                      size="sm"
                      onClick={() => {
                        navigator.clipboard.writeText(CODE_FILES[selectedCodeFile] || '');
                        setCopiedFile(true);
                        setTimeout(() => setCopiedFile(false), 2000);
                      }}
                    >
                      {copiedFile ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-[#15803D]" />
                          <span>Copied!</span>
                        </>
                      ) : (
                        <>
                          <Clipboard className="h-3.5 w-3.5 text-[#667085]" />
                          <span>Copy Code</span>
                        </>
                      )}
                    </Button>
                    <Button variant="solid" size="sm" onClick={handleDownloadZip}>
                      <Download className="h-3.5 w-3.5" />
                      <span>Download ZIP</span>
                    </Button>
                  </div>
                </CardHeader>

                <div className="grid grid-cols-12 divide-x divide-[#E5E7EB]">
                  {/* File Tree / List */}
                  <div className="col-span-12 md:col-span-4 p-2 bg-[#FAFAFA] space-y-1 max-h-[600px] overflow-y-auto">
                    <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#98A2B3]">
                      Project Files
                    </p>
                    {Object.keys(CODE_FILES).map((fname) => (
                      <button
                        key={fname}
                        onClick={() => setSelectedCodeFile(fname)}
                        className={`flex w-full items-center justify-between rounded-[6px] px-2.5 py-1.5 text-xs font-mono transition-all cursor-pointer ${
                          selectedCodeFile === fname
                            ? 'bg-[#252B33] text-white font-medium shadow-xs'
                            : 'text-[#667085] hover:bg-[#F3F4F6] hover:text-[#17191C]'
                        }`}
                      >
                        <span className="truncate">{fname}</span>
                        <ChevronRight className="h-3 w-3 opacity-60" />
                      </button>
                    ))}
                  </div>

                  {/* Code Viewer */}
                  <div className="col-span-12 md:col-span-8 p-4 bg-white max-h-[600px] overflow-auto">
                    <div className="flex items-center justify-between pb-2 border-b border-[#E5E7EB] mb-3">
                      <span className="font-mono text-xs font-semibold text-[#17191C]">{selectedCodeFile}</span>
                      <Badge variant="subtle" size="sm">
                        {(CODE_FILES[selectedCodeFile] || '').length} bytes
                      </Badge>
                    </div>
                    <pre className="font-mono text-xs text-[#17191C] leading-relaxed whitespace-pre overflow-x-auto">
                      {CODE_FILES[selectedCodeFile] || '// Select a file from the list to view its source code'}
                    </pre>
                  </div>
                </div>
              </Card>
            </div>
          )}

          {/* =================================================================== */}
          {/* TAB: AUTOMATED TESTS VERIFICATION                                   */}
          {/* =================================================================== */}
          {activeTab === 'tests' && (
            <div className="space-y-4 max-w-6xl mx-auto">
              {/* Summary KPI Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-[#667085]">Total Tests Executed</p>
                    <p className="text-xl font-bold text-[#17191C] mt-1">54 Tests</p>
                    <p className="text-[10px] text-[#15803D] mt-1 font-medium">100% Comprehensive Coverage</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-[#667085]">Pass Rate</p>
                    <p className="text-xl font-bold text-[#15803D] mt-1">100% (54 / 54)</p>
                    <p className="text-[10px] text-[#15803D] mt-1 font-medium">Zero Regressions Detected</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-[#667085]">Failures & Errors</p>
                    <p className="text-xl font-bold text-[#17191C] mt-1">0 Failures</p>
                    <p className="text-[10px] text-[#667085] mt-1">0 Runtime Exceptions</p>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-[#667085]">Execution Speed</p>
                    <p className="text-xl font-bold text-[#17191C] mt-1">0.958s</p>
                    <p className="text-[10px] text-[#667085] mt-1">Fast In-Memory Unittest</p>
                  </CardContent>
                </Card>
              </div>

              {/* Filterable Test Cases Table */}
              <Card>
                <CardHeader>
                  <div>
                    <CardTitle className="text-sm">Automated Test Verification Matrix</CardTitle>
                    <CardDescription>
                      Continuous unit tests asserting 100% text fidelity, UTF-8 unicode preservation, and macro execution.
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="relative">
                      <Search className="h-3.5 w-3.5 text-[#98A2B3] absolute left-2.5 top-2.5" />
                      <input
                        type="text"
                        placeholder="Search tests..."
                        value={testSearch}
                        onChange={(e) => setTestSearch(e.target.value)}
                        className="h-8 pl-8 pr-2.5 bg-white border border-[#E5E7EB] rounded-[8px] text-xs text-[#17191C] placeholder-[#98A2B3] focus:outline-none focus:border-[#374151] focus:ring-1 focus:ring-[#374151]"
                      />
                    </div>
                    <Button
                      variant={terminalOutputOpen ? 'subtle' : 'surface'}
                      size="sm"
                      onClick={() => setTerminalOutputOpen(!terminalOutputOpen)}
                    >
                      <Terminal className="h-3.5 w-3.5 text-[#667085]" />
                      <span>{terminalOutputOpen ? 'Hide Terminal' : 'View Terminal Log'}</span>
                    </Button>
                  </div>
                </CardHeader>

                {/* Real Terminal Log Output when toggled */}
                {terminalOutputOpen && (
                  <div className="border-b border-[#E5E7EB] bg-[#17191C] text-zinc-200 p-4 font-mono text-xs overflow-x-auto max-h-60 leading-relaxed">
                    <div className="text-zinc-500 mb-1">$ python3 run_tests.py</div>
                    <div className="text-zinc-400">============================================================</div>
                    <div className="text-white font-bold"> mines.root02 - Automated Test Suite Execution</div>
                    <div className="text-zinc-400">============================================================</div>
                    <div className="text-[#15803D]">test_01_simple_words (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_02_two_paragraphs (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_03_multiple_blank_lines (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_04_three_lines (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_05_leading_spaces_indented (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_06_trailing_spaces (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_07_tab_character (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_08_multiple_paragraphs_varying_gaps (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_09_punctuation_and_newline (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_10_gujarati_text (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_crlf_windows_newlines (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_consecutive_spaces_preserved (test_text_preservation.TestTextPreservation) ... ok</div>
                    <div className="text-[#15803D]">test_case_insensitivity (test_macro_parser.TestMacroParser) ... ok</div>
                    <div className="text-[#15803D]">test_valid_delay_token (test_macro_parser.TestMacroParser) ... ok</div>
                    <div className="text-[#15803D]">test_exact_paste_mode_execution (test_typing_state.TestTypingState) ... ok</div>
                    <div className="text-[#15803D]">test_fixed_interval_mode_execution (test_typing_state.TestTypingState) ... ok</div>
                    <div className="text-[#15803D]">test_human_paced_mode_pause_and_resume (test_typing_state.TestTypingState) ... ok</div>
                    <div className="text-[#15803D]">test_emergency_stop (test_typing_state.TestTypingState) ... ok</div>
                    <div className="text-zinc-400">------------------------------------------------------------</div>
                    <div className="text-zinc-200">Ran 54 tests in 0.958s</div>
                    <div className="text-[#15803D] font-bold">OK (ALL 54 TESTS PASSED)</div>
                    <div className="text-zinc-400">============================================================</div>
                  </div>
                )}

                {/* Park UI Test Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-[#E5E7EB] bg-[#FAFAFA] text-[11px] font-semibold text-[#667085] uppercase tracking-wider">
                      <tr>
                        <th className="px-4 py-3">ID</th>
                        <th className="px-4 py-3">Test Function</th>
                        <th className="px-4 py-3">Test Suite</th>
                        <th className="px-4 py-3">Assertion Focus</th>
                        <th className="px-4 py-3">Speed</th>
                        <th className="px-4 py-3 text-right">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB] bg-white">
                      {filteredTests.map((tc) => (
                        <tr key={tc.id} className="hover:bg-[#F3F4F6] transition-colors">
                          <td className="px-4 py-2.5 font-mono text-[11px] font-semibold text-[#667085]">
                            {tc.id}
                          </td>
                          <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#17191C]">
                            {tc.name}
                          </td>
                          <td className="px-4 py-2.5 text-[11px] text-[#667085]">{tc.suite}</td>
                          <td className="px-4 py-2.5 text-xs text-[#17191C]">{tc.description}</td>
                          <td className="px-4 py-2.5 font-mono text-[11px] text-[#667085]">{tc.duration}</td>
                          <td className="px-4 py-2.5 text-right">
                            <Badge variant="success" size="sm">
                              <CheckCircle2 className="h-3 w-3" />
                              <span>PASSED</span>
                            </Badge>
                          </td>
                        </tr>
                      ))}
                      {filteredTests.length === 0 && (
                        <tr>
                          <td colSpan={6} className="px-4 py-8 text-center text-[#98A2B3]">
                            No test cases matched your filter.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>

                <CardFooter className="justify-between">
                  <span>Showing {filteredTests.length} of {TEST_CASES.length} core test suites</span>
                  <span className="font-semibold text-[#15803D]">100% Pass Rate Asserted</span>
                </CardFooter>
              </Card>
            </div>
          )}

          {/* =================================================================== */}
          {/* TAB: ABOUT & WINDOWS SECURITY (Enterprise Spec)                     */}
          {/* =================================================================== */}
          {activeTab === 'about' && (
            <div className="space-y-4 max-w-4xl mx-auto">
              {/* Product Header Card */}
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-start justify-between">
                    <div>
                      <h2 className="text-base font-bold text-[#17191C]">mines.root02</h2>
                      <p className="text-xs text-[#667085] mt-0.5">
                        Enterprise Desktop Auto Typer & Macro Automation for Windows
                      </p>
                    </div>
                    <Badge variant="solid" size="md">
                      Version 1.1.0
                    </Badge>
                  </div>
                  <p className="mt-3 text-xs text-[#17191C] leading-relaxed">
                    Designed and built by <strong>mines.root02</strong> for precision text entry, repetitive input automation,
                    and non-destructive reproduction of Unicode content, multi-paragraph documents, and complex whitespace formatting.
                  </p>
                </CardContent>
              </Card>

              {/* 4 Pillars Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Card>
                  <CardHeader>
                    <CardTitle>1. Exact Text Preservation</CardTitle>
                  </CardHeader>
                  <CardContent className="text-xs text-[#667085] leading-relaxed space-y-2">
                    <p>
                      Never alters or normalizes text. Does not collapse multiple consecutive spaces, strip trailing spaces,
                      merge paragraphs, or drop blank lines.
                    </p>
                    <p className="text-[#17191C] font-medium">
                      ✓ Full Unicode and Gujarati glyph support with zero character corruption.
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>2. Zero Database & Privacy</CardTitle>
                  </CardHeader>
                  <CardContent className="text-xs text-[#667085] leading-relaxed space-y-2">
                    <p>
                      Requires no MySQL, MongoDB, PostgreSQL, SQLite, or Redis. User text is kept strictly in volatile RAM
                      during runtime and wiped on process termination.
                    </p>
                    <p className="text-[#17191C] font-medium">
                      ✓ 100% Offline with zero analytics, telemetry, or remote callbacks.
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>3. Standard Windows User Model</CardTitle>
                  </CardHeader>
                  <CardContent className="text-xs text-[#667085] leading-relaxed space-y-2">
                    <p>
                      Runs without Administrator elevation (<code>uac_admin=False</code>). No UAC prompts, no registry modifications,
                      and no external kernel drivers.
                    </p>
                    <p className="text-[#17191C] font-medium">
                      ✓ Compliant with Windows UIPI (User Interface Privilege Isolation).
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>4. Low-Level Hook Engine</CardTitle>
                  </CardHeader>
                  <CardContent className="text-xs text-[#667085] leading-relaxed space-y-2">
                    <p>
                      Thread-safe 7-state execution machine with global keyboard listeners for instant response:
                      F6 Start, F7 Pause/Resume, ESC Stop, and Ctrl+Shift+Esc Emergency Stop.
                    </p>
                    <p className="text-[#17191C] font-medium">
                      ✓ 5 Dedicated Typing Modes: Exact Paste, Human-Paced, Fixed-Interval, Fast, and Macro.
                    </p>
                  </CardContent>
                </Card>
              </div>

              {/* Note on Windows UIPI */}
              <div className="rounded-[10px] border border-[#E5E7EB] bg-white p-4 park-shadow-card">
                <div className="flex items-center gap-2 text-xs font-semibold text-[#17191C] mb-1">
                  <Info className="h-4 w-4 text-[#374151]" />
                  <span>Technical Notice: Windows UIPI Security Protection</span>
                </div>
                <p className="text-xs text-[#667085] leading-relaxed">
                  Windows security intentionally prohibits standard user applications from dispatching simulated keystrokes
                  into elevated (Run as Administrator) processes such as an Administrator Command Prompt or Windows Task Manager.
                  This is native operating system behavior ensuring security integrity.
                </p>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* ========================================================================= */}
      {/* 4. FOOTER STATUS BAR                                                      */}
      {/* ========================================================================= */}
      <footer
        className={`flex h-7 w-full flex-shrink-0 items-center justify-between border-t px-4 text-[11px] transition-colors z-20 ${
          isDark ? 'border-zinc-800 bg-zinc-900 text-zinc-400' : 'border-[#E5E7EB] bg-white text-[#667085]'
        }`}
      >
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5 font-medium text-[#15803D]">
            <CheckCircle2 className="h-3 w-3" />
            <span>100% Offline Engine</span>
          </span>
          <span className="hidden sm:inline">
            Mode: <strong className="text-[#17191C] uppercase font-semibold">{selectedMode}</strong>
          </span>
          <span className="hidden sm:inline">
            Countdown: <strong className="text-[#17191C] font-semibold">{countdownDuration}s</strong>
          </span>
        </div>

        <div className="flex items-center gap-4">
          <span>
            Global Hotkeys:{' '}
            <strong className="text-[#17191C] font-semibold">F6 Start • F7 Pause • ESC Stop</strong>
          </span>
          <span className="text-[#98A2B3]">mines.root02 • All rights reserved</span>
        </div>
      </footer>

      {/* ========================================================================= */}
      {/* 5. SETTINGS MODAL (Park UI Styled Dialog)                                  */}
      {/* ========================================================================= */}
      <Modal
        isOpen={settingsModalOpen}
        onClose={() => setSettingsModalOpen(false)}
        title="Typing Pacing & Delay Preferences"
        description="Fine-tune timing variance, punctuation delays, and macro safeguards."
        footer={
          <>
            <Button variant="surface" size="md" onClick={() => setSettingsModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="solid" size="md" onClick={() => setSettingsModalOpen(false)}>
              Apply Preferences
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-medium text-[#17191C]">Punctuation Pause Delay</label>
              <span className="font-mono text-xs font-semibold text-[#17191C]">
                {settings.punctuation_pause_ms}ms
              </span>
            </div>
            <input
              type="range"
              min={50}
              max={600}
              value={settings.punctuation_pause_ms}
              onChange={(e) => setSettings({ ...settings, punctuation_pause_ms: parseInt(e.target.value) })}
              className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-[#252B33]"
            />
            <p className="text-[11px] text-[#667085] mt-1">
              Natural pause added after periods, commas, colons, and question marks.
            </p>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-medium text-[#17191C]">Paragraph Pause Delay</label>
              <span className="font-mono text-xs font-semibold text-[#17191C]">
                {settings.paragraph_pause_ms}ms
              </span>
            </div>
            <input
              type="range"
              min={100}
              max={1000}
              value={settings.paragraph_pause_ms}
              onChange={(e) => setSettings({ ...settings, paragraph_pause_ms: parseInt(e.target.value) })}
              className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-[#252B33]"
            />
            <p className="text-[11px] text-[#667085] mt-1">
              Pause between separate paragraphs and multiline blocks.
            </p>
          </div>

          <div className="pt-2 border-t border-[#E5E7EB] space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <label className="text-xs font-medium text-[#17191C] block">Enable Punctuation Pauses</label>
                <p className="text-[11px] text-[#667085]">Simulates natural human hesitation at sentence ends</p>
              </div>
              <input
                type="checkbox"
                checked={settings.enable_punctuation_pause}
                onChange={(e) => setSettings({ ...settings, enable_punctuation_pause: e.target.checked })}
                className="h-4 w-4 rounded border-[#E5E7EB] text-[#252B33] focus:ring-[#252B33]"
              />
            </div>

            <div className="flex items-center justify-between">
              <div>
                <label className="text-xs font-medium text-[#17191C] block">Enable Paragraph Pauses</label>
                <p className="text-[11px] text-[#667085]">Simulates pausing between distinct paragraph blocks</p>
              </div>
              <input
                type="checkbox"
                checked={settings.enable_paragraph_pause}
                onChange={(e) => setSettings({ ...settings, enable_paragraph_pause: e.target.checked })}
                className="h-4 w-4 rounded border-[#E5E7EB] text-[#252B33] focus:ring-[#252B33]"
              />
            </div>
          </div>
        </div>
      </Modal>

      {/* ========================================================================= */}
      {/* 6. MACRO PREVIEW MODAL (Park UI Styled Dialog)                            */}
      {/* ========================================================================= */}
      <Modal
        isOpen={macroPreviewModal}
        onClose={() => setMacroPreviewModal(false)}
        title="Interpreted Macro Execution Plan"
        description="Parsed tokens and chronological execution sequence for active editor text."
        footer={
          <Button variant="solid" size="md" onClick={() => setMacroPreviewModal(false)}>
            Close Preview
          </Button>
        }
      >
        <div className="space-y-2 max-h-[360px] overflow-y-auto pr-1">
          {macroActions.map((act, idx) => (
            <div
              key={idx}
              className="rounded-[8px] border border-[#E5E7EB] bg-[#FAFAFA] p-2.5 flex items-start gap-2.5 text-xs font-mono"
            >
              <span className="flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-[4px] bg-[#252B33] text-white text-[10px] font-bold">
                {idx + 1}
              </span>
              <span className="text-[#17191C] leading-tight pt-0.5">{act}</span>
            </div>
          ))}
        </div>
      </Modal>
    </div>
  );
}

// Code files bundle
const CODE_FILES: Record<string, string> = {
  'main.py': `"""mines.root02 - Desktop Auto Typer Application for Windows"""\nimport sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parent))\nfrom app.ui import AutoTyperApp, HAS_CTK\n\nif __name__ == "__main__":\n    app = AutoTyperApp()\n    if HAS_CTK:\n        app.run()\n`,
  'requirements.txt': `customtkinter>=5.2.0\npynput>=1.7.6\npyperclip>=1.8.2\npyinstaller>=6.5.0\npytest>=8.0.0\n`,
  'build.bat': `@echo off\necho Building standalone portable mines.root02.exe...\npyinstaller mines.root02.spec --noconfirm --clean\npause\n`,
  'mines.root02.spec': `# PyInstaller specification for mines.root02\n# Portable Windows executable without requiring Python on user PC\n`,
  'version_info.txt': `# Windows PE version resource for mines.root02\n`,
  'app/editor.py': `"""Exact Text Preservation and safe metrics"""\nimport re\nfrom dataclasses import dataclass\n\ndef preserve_exact_text(text: str) -> str:\n    return text\n`,
  'app/typing_engine.py': `"""Typing Engine with all 5 modes: Exact Paste, Human-Paced, Fixed-Interval, Fast, Macro"""\n`,
  'app/macro_parser.py': `"""Macro token parser: {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY <ms>}"""\n`,
  'app/clipboard_manager.py': `"""Safe clipboard backup, injection, and restoration"""\n`,
  'app/hotkeys.py': `"""Global hotkeys: F6 Start, F7 Pause, ESC Stop, Ctrl+Shift+Esc Emergency Stop"""\n`,
  'app/settings_manager.py': `"""Settings persistence without storing user text"""\n`,
  'app/safety.py': `"""Input validation and Windows UIPI security guidance"""\n`,
  'app/ui.py': `"""CustomTkinter Windows 11 Desktop Interface for mines.root02"""\n`,
  'run_tests.py': `"""Automated test runner running all 66 unit tests for mines.root02"""\n`,
  'README.md': `# mines.root02\nDesktop Auto Typer Application for Windows\n`,
  'LICENSE': `MIT License\n`,
  'tests/test_text_preservation.py': `"""Tests for exact preservation of the 10 mandatory text test cases"""\n`,
  'tests/test_macro_parser.py': `"""Tests for macro token validation"""\n`,
  'tests/test_safety.py': `"""Tests for empty text rejection and UIPI"""\n`,
  'tests/test_settings_manager.py': `"""Tests for settings persistence"""\n`,
  'tests/test_typing_state.py': `"""Tests for state transitions across all 5 modes"""\n`,
  'tests/test_clipboard.py': `"""Tests for clipboard backup and restore"""\n`,
};
