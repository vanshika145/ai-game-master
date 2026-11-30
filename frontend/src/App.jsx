import { useEffect, useState } from "react";
import { ApiError, checkHealth, sendTurn, startNewGame } from "./api/client.js";
import DebugPanel from "./components/DebugPanel.jsx";
import GameLayout from "./components/GameLayout.jsx";
import Header from "./components/Header.jsx";
import IntroScreen from "./components/IntroScreen.jsx";

const SESSION_STORAGE_KEY = "agm_session_id";

function createSessionId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `g-${crypto.randomUUID().slice(0, 8)}`;
  }
  return `g-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
}

function makeEntry(kind, text, actions = null) {
  return {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    kind,
    text,
    actions,
  };
}

export default function App() {
  const [isOnline, setIsOnline] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [gameState, setGameState] = useState(null);
  const [entries, setEntries] = useState([]);
  const [commandInput, setCommandInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastFailedInput, setLastFailedInput] = useState(null);
  const [lastTurnDebug, setLastTurnDebug] = useState(null);

  useEffect(() => {
    let active = true;

    async function init() {
      const online = await checkHealth();
      if (!active) return;
      setIsOnline(online);

      const savedId = localStorage.getItem(SESSION_STORAGE_KEY);
      if (online && savedId) {
        setIsLoading(true);
        try {
          const data = await sendTurn(savedId, "look");
          if (!active) return;
          setSessionId(savedId);
          setGameState(data.state);
          setEntries([makeEntry("narration", data.narration, data.actions)]);
          setLastTurnDebug({
            actions: data.actions,
            needs_clarification: data.needs_clarification,
          });
        } catch (err) {
          if (!active) return;
          if (err instanceof ApiError && err.status === 404) {
            localStorage.removeItem(SESSION_STORAGE_KEY);
          }
        } finally {
          if (active) setIsLoading(false);
        }
      }
    }

    init();
    return () => {
      active = false;
    };
  }, []);

  async function handleStartNewGame(initialCommand = null) {
    if (isLoading) return;
    setIsLoading(true);
    setError(null);
    setLastFailedInput(null);

    const newId = createSessionId();
    try {
      const data = await startNewGame(newId);
      localStorage.setItem(SESSION_STORAGE_KEY, data.session_id);
      setSessionId(data.session_id);
      setGameState(data.state);
      setEntries([makeEntry("narration", data.narration)]);
      setLastTurnDebug(null);
      setCommandInput("");
      setIsOnline(true);

      if (typeof initialCommand === "string" && initialCommand.trim()) {
        await executeTurn(initialCommand.trim(), data.session_id, false);
      }
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Unable to start a new game right now.";
      setError({ message: msg, canRetry: false });
      if (err instanceof ApiError && err.isNetworkError) {
        setIsOnline(false);
      }
    } finally {
      setIsLoading(false);
    }
  }

  async function executeTurn(inputText, activeSessionId = sessionId, manageLoading = true) {
    if (!activeSessionId || !inputText.trim()) return;
    if (manageLoading) setIsLoading(true);
    setError(null);
    setLastFailedInput(null);

    setEntries((prev) => [...prev, makeEntry("player", inputText)]);
    setCommandInput("");

    try {
      const data = await sendTurn(activeSessionId, inputText);
      setIsOnline(true);
      setGameState(data.state);
      setLastTurnDebug({
        actions: data.actions,
        needs_clarification: data.needs_clarification,
      });

      if (data.needs_clarification) {
        setEntries((prev) => [...prev, makeEntry("clarification", data.narration)]);
      } else {
        setEntries((prev) => [
          ...prev,
          makeEntry("narration", data.narration, data.actions),
        ]);
      }
    } catch (err) {
      const isApiErr = err instanceof ApiError;
      const msg = isApiErr
        ? err.message
        : "The Game Master is temporarily unavailable.";
      const canRetry = isApiErr ? err.isUnavailable : true;

      if (isApiErr && err.isNetworkError) {
        setIsOnline(false);
      }

      setLastFailedInput(canRetry ? inputText : null);
      setError({ message: msg, canRetry });
      setEntries((prev) => [...prev, makeEntry("error", msg)]);
    } finally {
      if (manageLoading) setIsLoading(false);
    }
  }

  function handleRetry() {
    if (!lastFailedInput || isLoading) return;
    executeTurn(lastFailedInput);
  }

  return (
    <div className="flex min-h-screen flex-col bg-stone-950 text-stone-100">
      <Header
        isOnline={isOnline}
        hasActiveGame={Boolean(gameState)}
        onNewGame={() => handleStartNewGame()}
        isLoading={isLoading}
      />

      {!gameState ? (
        <main className="flex-1">
          {error && (
            <div className="mx-auto max-w-2xl px-6 pt-6">
              <div
                role="alert"
                className="rounded-lg border border-rose-500/40 bg-rose-950/50 px-4 py-3 text-sm text-rose-100"
              >
                {error.message}
              </div>
            </div>
          )}
          <IntroScreen
            onStartGame={() => handleStartNewGame()}
            onSelectExample={(cmd) => handleStartNewGame(cmd)}
            isLoading={isLoading}
            isOnline={isOnline}
          />
        </main>
      ) : (
        <>
          <GameLayout
            entries={entries}
            state={gameState}
            commandInput={commandInput}
            onCommandChange={setCommandInput}
            onSubmitCommand={(cmd) => executeTurn(cmd)}
            isLoading={isLoading}
            error={error}
            onRetry={handleRetry}
            onDismissError={() => setError(null)}
            onNewGame={() => handleStartNewGame()}
          />
          <DebugPanel
            sessionId={sessionId}
            state={gameState}
            lastTurn={lastTurnDebug}
          />
        </>
      )}
    </div>
  );
}
