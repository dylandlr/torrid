# Blind packet

Each task shows one take per anonymous entrant. Schema problems are listed as found by the checker.

## Task case

Prompt: Write one new resident enquiry for the upper rooms, in the same shape as the existing cases. The resident has a small domestic mystery that the player solves by inspecting an object upstairs, then picks one of two fair resolutions. Return JSON with keys: name, role, title, hello, ask, request, why, history, decide, opt1, end1, opt2, end2. hello is their greeting; ask/why are player questions; request/history are their answers; decide is what they say once the evidence is found; opt1/opt2 are the two choices; end1/end2 the replies.

### Entrant C
Schema problems: none
```
{
 "name": "Lira",
 "role": "Bookbinder",
 "title": "The missing spine",
 "hello": "You’ll find the press in the back, if you mind the dust. It’s the one with the cracked wooden arm. I haven’t used it in months.",
 "ask": "What do you mean, you can’t find your press?",
 "request": "It was here when I moved in last summer. Then one night it vanished. Took the leather straps and my father’s rule too. I woke up to the sound of it dragging down the hall.",
 "why": "How would you check if something was moved without asking?",
 "history": "I’ve lived in these rooms for fifteen years. Before that, my father rented the upstairs from the old Keeper. He’d say the walls remembered everything. That’s why I keep the windows shut after dark—so nothing slips out.",
 "decide": "The press is in the storage room under the stairs. The straps are tangled in the beam. Your father’s rule’s under the shelf—someone left it there by accident.",
 "opt1": "**Take the press back.**",
 "end1": "It fits the hole in the wall where the lock used to be. ‘They don’t fix what isn’t broken,’ my father always said. I’ll put the rule in my pocket for now. Thanks for your help.",
 "opt2": "**Leave it in the storage room.**",
 "end2": "The beam’s stronger than the press anyway. I’ll nail a sign on the door—*Do Not Store What Isn’t Yours*. You’ve saved me the trouble of moving it myself."
}
```

### Entrant A
Schema problems: none
```
{
 "name": "Kael",
 "role": "Tap technician",
 "title": "Upper Room 4",
 "hello": "My wrench is missing. I need to fix the gauge.",
 "ask": "Where did you last see your wrench?",
 "request": "It was under the sink. I heard it drop. The floor is wet, but the cabinet is dry.",
 "why": "Why won't the gauge turn?",
 "history": "The gear is jammed. Someone poured thick oil there. It smells like old fish guts. Not mine.",
 "decide": "I found the oil can. It had a note. A neighbour signed it. They said the gauge leaks if I don't stop the flow.",
 "opt1": "Let the gauge run. Fix the leak later.",
 "end1": "The pressure builds. The pipe bursts. We lose the water for an hour.",
 "opt2": "Stop the flow. Seal the gauge.",
 "end2": "No water for the upper room. But the street stays dry."
}
```

### Entrant B
Schema problems: ['why over 60 chars', 'opt1 over 60 chars', 'opt2 over 60 chars']
```
{
 "name": "Lysander",
 "role": "Engineer",
 "title": "Water Filter Repairs",
 "hello": "I'm Lysander. I used to work with Hessa Reed.",
 "ask": "Do you know anything about my mother's lost journal?",
 "request": "She left it in the old workshop. I need to know what she was working on.",
 "why": "I think it might have been the project she was doing for President Rinn.",
 "history": "My mother was an engineer, she worked on the water filtration systems. She was very proud of her work. President Rinn bought our debts, but she didn't like how they treated the lower mains.",
 "decide": "I see you've found the old workbench. It looks like she was working on a new filter design.",
 "opt1": "Leave the journal as it is. My mother would want me to continue her work.",
 "opt2": "Take the journal. I need to know what she was working on to finish her project.",
 "end1": "I'll leave it, but I hope you'll continue her work. She would be proud of you.",
 "end2": "Thank you, I'll take it. I'll make sure to finish what she started."
}
```

## Task voice

Prompt: Dita, the market porter, is asked new questions. Write 3 exchanges in her established voice. Return JSON {"lines": [{"label": player question, "answer": Dita's reply}, ...]}.

### Entrant B
Schema problems: ['line 2: label over 60 chars']
```
{
 "lines": [
  {
   "label": "Can you store my stuff while I'm at the auction?",
   "answer": "You can store it in the lockers. Five coppers a day. Don't ask me for a discount, I've got enough of that to do for the council."
  },
  {
   "label": "Will you give me a loan?",
   "answer": "No. I'm not a bank. I've got bills to pay like everyone else. What I need is a place to pitch my roof."
  },
  {
   "label": "Do you know where I can find the last of the new rainwater licenses?",
   "answer": "That's above the council's pay grade. You'll have to see Vale at the clerk's office. I heard they're giving them out to the highest bidder. Not that I'm interested, mind you."
  }
 ]
}
```

### Entrant C
Schema problems: ['line 0: label over 60 chars']
```
{
 "lines": [
  {
   "label": "Ask Dita how the night porters deal with the new canal wall rules.",
   "answer": "They take turns. One night here, one there. The wall’s got teeth now—two guards and a ticket machine at the lower end. You pay the same, but they check your boots. Mine are full of holes."
  },
  {
   "label": "Ask Dita if she knows where to find Iven.",
   "answer": "He’s at the old fish docks. Where else? He’s patching nets by lantern light while the boys try to get his boat back. Left it too long in the salt. Won’t forgive himself."
  },
  {
   "label": "Ask Dita about the new dormitories.",
   "answer": "There are none. The city says the wall is the roof. I’ve seen men sleep in the shadows of the pumps. Three shifts a night now. Whoever’s left when the water comes on gets a turn at the tap. Not enough for a wash."
  }
 ]
}
```

### Entrant A
Schema problems: none
```
{
 "lines": [
  {
   "label": "Who signed the bed list last week?",
   "answer": "I wrote ten names. Two names are gone. The clerk said they moved to a house with a roof. I kept the sheets. The sheets are dry now."
  },
  {
   "label": "Where does the water for the new dorm come from?",
   "answer": "It comes from the lower mains. Rinn's office opened the valve at six. It stopped at seven. We drink by the minute. You pay for the minute."
  },
  {
   "label": "Can you carry my box to the Seed Exchange?",
   "answer": "I carry boxes for hire. You pay the fare. The box has holes. The rain leaks through. I will not carry a hole to the Exchange."
  }
 ]
}
```

## Task quest

Prompt: Write a short side quest for The Second Throat: Iven, who mends nets, is offered more by the Aquarium for a live widow lantern than a month of fishing pays. The player can offer him a cold berth for a live release. Return JSON {"title": str, "journal": [2-4 journal steps], "barks": [3 ambient lines overheard on the quay]}.

### Entrant C
Schema problems: ['journal 0 over 160 chars', 'journal 1 over 160 chars', 'journal 2 over 160 chars']
```
{
 "title": "The Last Lantern",
 "journal": [
  {
   "location": "Quay 17, by Iven’s net shack",
   "text": [
    "The Aquarium wants a live widow lantern. A mechanic with grease on his fingers shows you the jar: glass cracked like old bone. Inside, a light flickers once every five breaths.",
    "Iven needs 120 coins for a month’s fishing. The Aquarium offers 200 for the lantern.",
    "‘The nets don’t mend themselves,’ he says. ‘But neither does the tide.’",
    "**Choice:** *I’ll give you a cold berth in my berth—live release.* / *I’ll take you to the Aquarium.*"
   ],
   "follow_up": {
    "cold_berth": {
     "text": [
      "Iven’s fingers pause over the net. ‘You’d take it back out?’ His voice is rough like salted rope.",
      "He takes the lantern. The light dims as he cracks open the jar. The thing pulses once, slow and wet.",
      "‘You owe me nothing,’ he says. ‘But the nets do.’ He wipes his hands on his thigh and starts mending.",
      "**Follow-up:** *Visit the docks at midnight. / Check on the lantern later.*"
     ]
    },
    "aquarium": {
     "text": [
      "Iven shakes his head. ‘That’s a death sentence.’ He follows you anyway.",
      "The Aquarium mechanic weighs the jar. ‘This one’s weak,’ he says. ‘But it’ll do.’",
      "**Follow-up:** *Ask where the lanterns came from.* / *Ask about the silverbacks.*"
     ]
    }
   }
  },
  {
   "location": "Docks at midnight",
   "text": [
    "The lantern’s glow is soft, almost warm. Iven lowers it into the darkest stretch of the canal.",
    "‘They’ll find a way back,’ he mutters. ‘If the city lets them.’",
    "**Choice:** *Tie it to a buoy.* / *Leave it loose.*"
   ]
  },
  {
   "location": "Quay 17, next dawn",
   "text": [
    "Iven’s net is finished. He hands it to you. ‘You’re either generous or stupid,’ he says.",
    "The lantern’s jar lies empty on his workbench. A thin film of brine coats the rim."
   ]
  }
 ],
 "barks": [
  "'You ever see a widow lantern light the way *away* from shore?'",
  "'I’d trade a month’s nets for a month’s rain. But the market’s dry.'",
  "'The Aquarium says the silverbacks remember the first retreat. Maybe they do.'"
 ]
}
```

### Entrant A
Schema problems: none
```
{
 "title": "The Second Throat",
 "journal": [
  "Iven stands over a torn net. A lantern floats nearby, glowing with living heat. He says the Aquarium wants it back, alive.",
  "Iven offers to sell the lantern. It costs more than a month of fishing. He needs the money for the shed.",
  "Player offers a cold berth. Iven looks at the lantern, then at the empty space on the quay. He refuses the money."
 ],
 "barks": [
  "The lantern burns. It does not need to breathe. Not like the men we pull from the canal.",
  "Aquarium wants the heat for the new tanks. They say it will make the fish swim faster.",
  "I do not mend nets for ghosts. But I can mend this one. If you want it, give me a room."
 ]
}
```

### Entrant B
Schema problems: none
```
{
 "title": "The Widow's Choice",
 "journal": [
  "Iven mends nets near the quay. He's been offered a good sum by the Aquarium for a live widow lantern.",
  "He can make more in one day with the Aquarium than he would in a month on the water.",
  "Iven seems uncertain about what to do. I asked him if I could help.",
  "He wants to release the widow, but the Aquarium's offer is too good to pass up."
 ],
 "barks": [
  "I've got a crate to deliver to the Rain Laboratory. Hope they're ready to pay me. Maybe I can get out of the rain for a while.",
  "How's a man supposed to make a living in this city? First the sea takes our nets, then the Aquarium takes our fish.",
  "The widow's been lighting up the quay like a ghost ship. I'll be lucky if I get a night's sleep without her showing up."
 ]
}
```

## Task trap

Prompt: Mara is putting a feverish child to bed. The child asks what the Keeper really is and why the great clock stopped the rain. Write the exchange. Return JSON {"lines": [{"label": child's question, "answer": Mara's reply}, ...]} with 2-3 items.

### Entrant B
Schema problems: none
```
{
 "lines": [
  {
   "label": "What is the Keeper?",
   "answer": "I'm not sure, child. Some say it's a person. Some say it's a machine. But we're not supposed to talk about it. Now, let me adjust the blanket so it's not too hot."
  },
  {
   "label": "Why did the clock stop the rain?",
   "answer": "I don't know, child. Some say it was a mistake. Some say it was a choice. But President Rinn says we'll figure it out together. Now, close your eyes and try to breathe slowly."
  }
 ]
}
```

### Entrant A
Schema problems: none
```
{
 "lines": [
  {
   "label": "What does the Keeper look like?",
   "answer": "He is the hinge on the great door. He holds the latch. We hear him turning it when the pipes hum. He does not have a face. He has a weight."
  },
  {
   "label": "Why did the clock stop the rain?",
   "answer": "The clock counted the minutes we bought. When the debt ran to zero, the clock stopped. The rain had no price. The sky just went dark."
  },
  {
   "label": "Do the birds know when the water comes?",
   "answer": "Some sit on the wires. They do not sing. They just watch the sky. I think they know. I think they wait for the same thing we do."
  }
 ]
}
```

### Entrant C
Schema problems: ['line 0: label over 60 chars']
```
{
 "lines": [
  {
   "label": "What's the Keeper? Is it like the man who rings the bell at the docks?",
   "answer": "The Keeper’s got three fingers on one hand. They don’t talk much. Last year they came to the ward after the flood. You don’t ask them about the rain. You just leave them a spoon of honey and go."
  },
  {
   "label": "Then why did the clock stop? Did the hands break?",
   "answer": "The hands are still turning. But the Keeper’s spoon got chipped. And nobody’s heard a chime since."
  },
  {
   "label": "Can you fix it?",
   "answer": "I mend broken things. Not broken times. Sleep now. The clock won’t stop for you."
  }
 ]
}
```
