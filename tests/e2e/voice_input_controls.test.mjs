import test from 'node:test';
import assert from 'node:assert/strict';
import {bindVoiceInputControls} from '../../apps/kiosk/voice-input-controls.js';
function fixture(t) {
 const button=Object.assign(new EventTarget(),{disabled:false}),discard=new EventTarget(),windowTarget=new EventTarget();
 const calls=[];let phase='idle';
 const controls=bindVoiceInputControls({button,windowTarget,input:{focus:()=>calls.push('focus')},
  voiceInput:{start:()=>calls.push('start'),finish:()=>calls.push('finish'),cancel:()=>calls.push('cancel')},
  getPhase:()=>phase,isBusy:()=>['preparing','recording','transcribing'].includes(phase)});
 t.after(()=>controls.destroy());
 return {button,discard,windowTarget,calls,controls,phase:value=>phase=value};
}
test('first click starts, releasing does nothing, second click finishes',t=>{
 const f=fixture(t);f.button.dispatchEvent(new Event('click'));f.phase('recording');
 f.button.dispatchEvent(new Event('pointerup'));assert.deepEqual(f.calls,['start']);
 f.button.dispatchEvent(new Event('click'));assert.deepEqual(f.calls,['start','finish']);
});
test('preparing can be cancelled; transcribing and disabled buttons ignore clicks',t=>{
 const f=fixture(t);f.phase('preparing');f.button.dispatchEvent(new Event('click'));
 f.phase('transcribing');f.button.dispatchEvent(new Event('click'));f.phase('idle');f.button.disabled=true;f.button.dispatchEvent(new Event('click'));
 assert.deepEqual(f.calls,['cancel']);
});
test('Escape and lost focus cancel, completion focuses editor',t=>{
 const f=fixture(t);f.phase('recording');f.windowTarget.dispatchEvent(new Event('blur'));const escape=new Event('keydown',{cancelable:true});Object.assign(escape,{key:'Escape'});f.windowTarget.dispatchEvent(escape);f.controls.onState('ready');
 assert.deepEqual(f.calls,['cancel','cancel','focus']);
});
test('repeated Enter cannot toggle the recorder',t=>{
 const f=fixture(t);const e=new Event('keydown',{cancelable:true});Object.assign(e,{key:'Enter',repeat:true});f.button.dispatchEvent(e);
 assert.equal(e.defaultPrevented,true);assert.deepEqual(f.calls,[]);
});
test('blur during unrelated busy query does not cancel idle voice input',t=>{
 const button=Object.assign(new EventTarget(),{disabled:false}),windowTarget=new EventTarget();
 const calls=[];
 const controls=bindVoiceInputControls({button,windowTarget,input:{focus:()=>calls.push('focus')},
  voiceInput:{start:()=>calls.push('start'),finish:()=>calls.push('finish'),cancel:()=>calls.push('cancel')},
  getPhase:()=>'idle',isBusy:()=>true});
 t.after(()=>controls.destroy());
 windowTarget.dispatchEvent(new Event('blur'));
 assert.deepEqual(calls,[]);
});
