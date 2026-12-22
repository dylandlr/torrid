// A reader can challenge the minister's conclusion before reading his report.
const trial=byId('trial');
const testimony={
  room:['room','Net Wharf  /  Vey','“Find my canary.”',
    'A minister points to two closed oak cupboards. His prize bird is in one of them. The other cupboard is supposed to be empty.\nBess Corren, a blind upholsterer, has come straight from breakfast. The government holds her under guard and makes her advise the president. A clerk waits to write down what she can do.',
    'Two oak cupboards face an empty chair. A jug, a glass and a writing pad sit on the desk.',
    [['Follow the threads','lives']]],
  lives:['lives','The Aether  /  Life','Two heartbeats',
    'In a world beside ours called the Aether, Bess sees a fine thread pass through each door. Each one pulses with a living heartbeat.\nThe clerk asks which way to point his pen.',
    'Two threads run from the chair, one through each door. The drawing shows both paths to the reader.',
    [['Point left','guess'],['Point right','guess'],['Wait a moment','breakfast']]],
  guess:['lives','What the threads tell her','“Shall I put that down?”',
    'The clerk is ready to give the minister an answer. Bess puts a finger on the nib.\nBoth threads beat fast. Either could belong to the canary. If she guesses right, this man will have her picking children out of crowds by the end of the week.',
    'Each cupboard still has a living occupant.',
    [['Recall breakfast','breakfast'],['Ask for water','pour']]],
  breakfast:['room','Earlier that morning','Four notes',
    'The last time the minister filled his glass, his canary sang the same four notes three times over. It had done it the morning before, too.\n“Before we finish,” Bess says, “would you mind?”',
    'The minister has left his water jug on the desk.',
    [['Ask for water','pour']]],
  pour:['pour','The room  /  Sound','Left. Four notes.',
    'The minister pours. A bird behind the left door sings four quick notes before the water reaches the rim. Bess recognises the breakfast song.\n“The left one,” she says. “And while you’re there, let the other one out.”',
    'Water strikes the glass. Four notes come from behind the left door. The right cupboard stays quiet.',
    [['Open both doors','open']]],
  open:['open','The minister’s trick','A second bird',
    'The minister takes his yellow canary out of the left cupboard. There’s a sparrow on the right. He’d put it there himself, as a test.\nWhat gave away the canary?',
    'A yellow canary in the left cage and a brown sparrow in the right.',
    [['The thread on the left','sparrow'],['The song she knew','canary']]],
  sparrow:['sparrow','The second cage','A sparrow has one too',
    'A life thread led Bess to the sparrow just as surely as it led her to the canary. Take the jug away and all she can say for certain is that the minister has shut two living things in his cupboards.',
    'The quiet sparrow grips its wooden perch.',
    [['Examine the canary','canary']]],
  canary:['canary','The first cage','The breakfast song',
    'Bess knew what the canary would do before the minister touched the jug. The song told her where it was. What the threads gave away was the lie about an empty cupboard.',
    'The canary grips its perch, its beak open.',
    [['Read the clerk’s report','report'],['Examine the sparrow','sparrow']]],
  report:['room','Office of the President  /  Filed copy','“Species identified through solid oak.”',
    'The clerk has left out the water. Bess makes him read his sentence back to her twice.\n“Anyone who’s ever had breakfast in his house,” she says, “knows what that little brute does when you pour.”',
    'The clerk’s sheet lies beside the water jug.',
    [['Test a magic thread','fork'],['Test a thread of fate','points'],['See the two birds','open']]],
  fork:[549,'Steam works  /  Magic','The fork falls silent',
    'A living fish called a choir shad lets the government draw heat from a buried sea. Idris Shaw, who has partial sight, can see a thread pull tight between fish and iron in the Aether while that heat crosses over.\nA keeper presses wool against the tuning fork that carries the fish’s beat. The thread falls slack. What has stopped?',
    'A worker presses wool to one prong beside a tank holding the fish.',
    [['The flow of extra heat','heat'],['The steam engine','boiler']]],
  heat:[549,'Steam works  /  Magic','No more heat is crossing',
    'The slack thread tells Idris exactly when the transfer stops. There is still a boiler full of hot steam. A keeper who needs to know the pressure reads the gauge.',
    'The strand runs from the living fish to the iron fork.',
    [['Try the railway switch','points'],['Return to the report','report']]],
  boiler:[549,'Steam works  /  Magic','The flywheel is still turning',
    'The engine can keep running on steam already in the boiler. The thread follows the heat arriving from the buried sea. That supply has stopped.',
    'The keeper holds wool against the fork.',
    [['Try the railway switch','points'],['Return to the report','report']]],
  points:[550,'Railway  /  Fate','Two routes remain',
    'Idris can send the next train to the hospital or the factory. For as long as the switch can change the journey, a thread of fate splits at his hand.\nWhat can he learn by following it?',
    'Two tracks divide at a lever on the hillside.',
    [['Which choice is still open','route'],['Who is on the train','passengers']]],
  route:[550,'Railway  /  Fate','One way left',
    'The front wheels cross the switch. One branch disappears. Idris knows the train is committed to its route. He still needs a passenger list to learn who is aboard.',
    'Beyond the switch, one line climbs towards a white building and another runs to the mill.',
    [['Test a magic thread','fork'],['Return to the report','report']]],
  passengers:[550,'Railway  /  Fate','“Ask the conductor.”',
    'The thread shows when Idris can still choose a different track. To find out how many beds the hospital will need, he has to lean out of the box and shout down to the conductor.',
    'The train has yet to appear at the switch.',
    [['Let the wheels pass','route']]]
};
let testimonyPath=[];
function showClue(key,goingBack=false){
  const [src,kicker,title,body,caption,options]=testimony[key];
  if(!goingBack)testimonyPath.push(key);
  trial.dataset.clue=key;
  byId('witnessimage').src=typeof src==='number'?collection.get(src).src:threads[src];
  byId('witnessimage').alt=caption;
  place('witnesscaption',caption);
  place('clerk',kicker);
  place('testimonytitle',title);
  byId('words').replaceChildren(...body.split('\n').map(text=>create('p','',text)));
  byId('answers').replaceChildren(...options.map(([text,next],i)=>{
    const c=create('button',i?'cta alt':'cta',text);
    c.dataset.next=next;
    c.onclick=()=>showClue(next);
    return c;
  }));
  byId('testback').hidden=testimonyPath.length<2;
  const folio=typeof src==='number'?src:551;
  place('testread','Read page '+folio+' ↗');
  byId('testread').onclick=()=>{trial.close();openWork(collection.get(folio),cards,false)};
  byId('testimonytitle').focus({preventScroll:true});
  byId('witness').scrollTop=0;
  document.querySelector('.testimony').scrollTop=0;
}
function startTrial(page=551){
  testimonyPath=[];
  if(!trial.open)trial.showModal();
  showClue(page===549?'fork':page===550?'points':'room');
}
byId('testback').onclick=()=>{
  if(testimonyPath.length>1){
    testimonyPath.pop();
    showClue(testimonyPath.at(-1),true);
  }
};
byId('trytrial').onclick=()=>startTrial(active.n);
byId('hear').onclick=byId('retrial').onclick=()=>startTrial();
byId('endtrial').onclick=()=>trial.close();
