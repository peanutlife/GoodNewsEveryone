/* "Let it go": the reader's words rise into a night sky and vanish; a kind send-off comes back.
   Nothing the reader writes leaves this function: no network calls, no storage, no analytics. */
(function () {
  var box = document.getElementById('let-it-go');
  var btn = document.getElementById('letgo-btn'), ta = document.getElementById('letgo-txt');
  var fl = document.getElementById('letgo-float'), orb = document.getElementById('letgo-orb');
  var reply = document.getElementById('letgo-reply'), again = document.getElementById('letgo-again');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var SENDOFFS = [
    "It's out there now, and it's not yours to carry. Go find a bit of sun today.",
    "Said and gone. The rest of today is yours.",
    "The universe has it from here. Go on, keep on keeping on.",
    "That took courage to put into words. Be gentle with yourself for the rest of the day.",
    "Released. Unclench your shoulders. Take one slow breath. There you go.",
    "It drifted off. Something small and good is waiting for you today. Keep an eye out.",
    "You named it, so it has less hold on you now. Onward.",
    "Gone into the quiet. Today still has plenty of good in it.",
    "Let the sky keep that one. You've got a day to enjoy.",
    "Heard, and let go. Go do one thing today just because you like it.",
    "That's off your chest. Drink some water, step outside, look up.",
    "The weight's lighter now. Carry on, you're doing better than you think.",
    "It's floating away. You don't have to chase it.",
    "You said your piece. Now go make the next hour a kind one.",
    "Up and out. Tomorrow you won't remember it the way it felt today.",
    "Sent to the stars. Somebody out there is rooting for you, and today it's us.",
    "Gone. Go easy, go kindly, go have a good day.",
    "It's not in your head anymore. Make some room for something nicer.",
    "Let go and noted by no one. Now treat yourself to something small.",
    "That one's been carried far enough. Walk on lighter.",
    "The ether has it. You have the rest of the day.",
    "Released into the wide blue. It's going to be an okay day. Maybe better.",
    "Off it goes. You've handled hard things before, and you'll handle today.",
    "It's out. Call someone you like, or just enjoy your own good company.",
    "Gone with the breeze. Find a window, a bit of light, a minute for yourself.",
    "You put it down. You don't have to pick it back up.",
    "That's the universe's problem now. Yours is deciding what to have for lunch.",
    "Let go. The day is still young enough to turn around.",
    "Spoken and released. Keep going, gently.",
    "It's smaller from up there. It'll look smaller to you soon, too.",
    "Floated away. Notice three good things before tonight; they'll be there.",
    "Done and dusted. Stretch, smile at a stranger, carry on.",
    "Gone. Remember: feelings are weather, not climate.",
    "It's out of your hands, in the best way. Enjoy your day.",
    "Released. You're allowed to feel good today anyway.",
    "Let it drift. The sun came up today, and so did you. That counts.",
    "That's lighter. Go do the next small thing, and only that.",
    "The stars took it. Now go be a little kind to yourself.",
    "Up it went. Here's to an easier afternoon.",
    "Gone. Whatever happens next, you don't face it with that extra weight.",
    "You let it go. That's a skill, and you just used it.",
    "Out it goes. Put on a song you love on the way to whatever's next.",
    "Released. Today doesn't have to be perfect to be good.",
    "That's gone. Keep on keeping on. You're good at it.",
    "Let go and lighter. Look for the helpers today; there are always some.",
    "It's off into the blue. Take the scenic route through the rest of your day.",
    "Done. You did the brave part. The rest is just Tuesday, or whatever day it is.",
    "Gone. Plant something, fix something, or simply rest. All count.",
    "Off it floats. May the next thing that happens make you smile.",
    "Said it, sent it. Now go enjoy the sun, even if it's behind a cloud.",
    "Let go. You're more than the worst thought of the day.",
    "It's out there with the stars now. Sleep well tonight.",
    "Released. Good things are still happening, quietly, all over the world. Including near you.",
    "That's off your plate. Leave room for dessert.",
    "Gone. Breathe in for four, out for six. Then on with your day.",
    "It floated off. Today is going to be a good day for you. Let's say so.",
    "The ether thanks you for sharing. Now go live a little.",
    "Let go. Some days are for getting through, and you're getting through.",
    "It's gone. The world is better with you in it, worry and all.",
    "Released. Step outside if you can; the sky's bigger than any one problem.",
    // a bit cheeky
    "Delivered. The universe said 'noted' and went back to its tea.",
    "Gone. That thought has been escorted off the premises.",
    "Sent. No reply needed, no read receipt, no follow-up meeting.",
    "Off it goes, past the moon, waving. You don't have to wave back.",
    "The universe has a very big inbox. It'll handle it. You go have breakfast.",
    "Filed under 'not my problem today'. Lovely filing.",
    "That one's someone else's weather now. Yours looks sunny.",
    "Consider it unsubscribed.",
    "Worry: launched. Shoulders: lowered. Snacks: recommended.",
    "Gone faster than a free doughnut in the office.",
    "You did the hard bit. The stars can carry the rest; they're very strong.",
    "Released back into the wild. It was never really yours to keep.",
    "Nice throw. That one cleared the atmosphere.",
    "Poof. Even the cat didn't see where it went.",
    "The universe would like you to know it has bigger things to deal with. So do you: today.",
    "Sent with no tracking number, on purpose.",
    "Out it goes. Close the tab on it, open a window instead.",
    "The world is mostly okay today, and honestly so are you.",
    "Worry deleted. No 'are you sure?' needed.",
    "Your brain just got a little more room. Fill it with something nice.",
  ];
  window.PEANUT_SENDOFFS = SENDOFFS;  // shared with the morning ritual
  var last = -1;
  function pick() { var i; do { i = Math.floor(Math.random() * SENDOFFS.length); } while (i === last && SENDOFFS.length > 1); last = i; return SENDOFFS[i]; }

  if (!box || !btn) { return; }
  btn.onclick = function () {
    var v = ta.value.trim(); if (!v) { ta.focus(); return; }
    fl.textContent = v; ta.value = ''; ta.blur(); v = null;
    btn.disabled = true; box.classList.add('sky'); box.classList.add('sending');
    reply.hidden = true; again.hidden = true;
    var rise = reduce ? 500 : 2600;
    fl.className = 'letgo-float ' + (reduce ? 'go-calm' : 'go');
    if (!reduce) { orb.className = 'letgo-orb up'; }
    setTimeout(function () {
      fl.textContent = ''; fl.className = 'letgo-float'; orb.className = 'letgo-orb';
      box.classList.remove('sending');
      reply.textContent = pick(); reply.hidden = false; again.hidden = false; btn.disabled = false;
      again.focus({ preventScroll: true });
    }, rise);
  };
  again.onclick = function () {
    reply.hidden = true; again.hidden = true; box.classList.remove('sky'); ta.focus();
  };
})();
