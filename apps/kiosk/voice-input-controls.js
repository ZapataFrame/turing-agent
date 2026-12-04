// Native button activation supports click, touch, Enter and Space.
export function bindVoiceInputControls({ button, input, voiceInput, getPhase, isBusy, windowTarget = window }) {
  const listeners = [];
  const listen = (target, event, handler) => { target.addEventListener(event, handler); listeners.push(() => target.removeEventListener(event, handler)); };
  listen(button, 'click', () => {
    if (button.disabled) return;
    const phase = getPhase();
    if (phase === 'recording') voiceInput.finish();
    else if (phase === 'preparing') voiceInput.cancel();
    else if (phase !== 'transcribing' && !isBusy()) voiceInput.start();
  });
  // Holding Enter must not generate repeated native activations.
  listen(button, 'keydown', event => {
    if (event.repeat && [' ', 'Enter'].includes(event.key)) event.preventDefault();
  });
  listen(windowTarget, 'keydown', event => {
    if (event.key === 'Escape' && ['preparing', 'recording', 'transcribing'].includes(getPhase())) {
      event.preventDefault();
      voiceInput.cancel();
    }
  });
  listen(windowTarget, 'blur', () => {
    if (['preparing', 'recording', 'transcribing'].includes(getPhase())) voiceInput.cancel();
  });
  return {
    onState(phase) { if (phase === 'ready') input.focus(); },
    destroy() { listeners.forEach(remove => remove()); },
  };
}
