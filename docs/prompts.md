# The prompts behind this project

For transparency, these are the instructions given to the AI assistant (Claude Opus 5.5, running in Claude Code). Grammar and wording were lightly cleaned up at the project owner's request. Nothing that changes the meaning was added or removed. The project owner's choices on the clarifying questions are given exactly as answered.

---

## 1. Initial request (7 December 2026, ~00:50 IST)

> A new Constitution Amendment Bill has been introduced in India. It is a bill right now, but it will soon become an Act. Is there a way I can show, through research, what happens if it goes wrong? People broadly agree on the rest of the bill. The main worry is the delimitation boundaries. On paper they will be drawn by an independent commission, but it is not really independent: directly or indirectly it could favour the ruling government, at least for now.
>
> I want you to research this properly and show the effects of gerrymandering. If gerrymandering "goes right", how many seats would the BJP get in the next election if the same voters voted the same way, mapping the old constituencies onto the newly created ones? And what happens if there is no gerrymandering?
>
> 1. First, create the best possible delimitation of each state based on population, and make a map of it. While you do this you must **not** have the vote data, not even in your context, so that you cannot gerrymander.
> 2. Second, map the same votes onto the new constituencies (colour them) and count how many seats the BJP would get, and in what ratio.
> 3. Then, with the election results available (search for them and add them to your context or the file system only at this stage), create the most optimised map for the BJP. Gerrymander in the best way possible while keeping populations almost equal, and report the stats. Research this thoroughly.
> 4. Third, gerrymander in the most negative way possible. Use the same votes as the previous election, but suppose the gerrymandering goes absolutely horribly and is done in the worst way instead of the best. How many seats would the BJP get?
>
> Keep it neutral: no political opinions. This is a purely mathematical optimisation done with Claude Opus 5.5, and you can say so. We have to be completely transparent. I have no motive to support or oppose anyone. Use the data in the best possible way, and keep the separation: no access to vote data for the first map.
>
> The idea came from this video: https://www.youtube.com/watch?v=XSFXrGVOaZI. If the video mentions other experiments that would make the research more interesting or give more findings, do those too.
>
> Create a proper file structure for the project and maintain the attached GitHub repository. It will be shared publicly, so keep that in mind. I'd prefer you not mention yourself in the text, though you can appear in the contributors.
>
> If you have questions, ask them now. I am going to sleep and want all the results when I wake up.

## 2. Clarifying questions asked by the assistant, and the owner's answers

| # | Question (abridged) | Answer |
|---|---|---|
| 1 | May I push commits to the public repo while you sleep? (Pushing the neutral maps *before* downloading any vote data gives a public timestamp for the blind protocol.) | "Keep committing and pushing as you like; I don't mind at all. Also, please run multiple experiments of the same thing, so I can report the independent numbers from all **three independent rounds** of the experiment." |
| 2 | Which seat scenarios? | **824 seats as per the bill** and **543 seats (today's allocation)**. The optional population-reapportionment scenario was *not* selected. |
| 3 | BJP contested ~440 seats and left the rest to allies. What should the gerrymander optimise? | **Optimise NDA, report BJP.** NDA votes are pooled per state; each NDA-won seat is credited to the largest NDA party in it. |
| 4 | How should AI assistance be disclosed? | **A short note plus contributor credit.** One line in the methodology, and the assistant appears as a commit co-author. |

## 3. Messages sent while the work was running

> You can also add my prompts (fix grammar and wording if needed) so that we can be as transparent as possible.

> Also document your flow and the steps you followed. Be as transparent as possible.

(The step-by-step record is in [`process_log.md`](process_log.md).)

> You are heating up my Mac. Can you do it in a way that doesn't heat it up? You can take more time if you want; I don't mind.

(Sent with a screenshot of CPU core temperatures between 79 and 99 °C.)

> You also have to document everything, even the time each step took: all the timestamps and everything, in as much detail as possible. Go ahead and do it.

(The timestamped record is in [`timeline.md`](timeline.md).)

> You are still heating up my Mac a lot.

(Sent with a screenshot showing performance cores at up to 103 °C. The response, a one-worker run under a thermal guard, is described in [`process_log.md`](process_log.md), steps 7d–7f and 12a.)

> How much more time do you think it is going to take?

> In the meantime, can you keep checking that the temperature of none of the cores crosses 95 °C?

## 4. After the results

The assistant asked whether to run extra robustness checks: the gerrymanders repeated with coarser (PC-level) votes and with a tighter population band, on one worker under the thermal guard, taking about two hours.

> Yes, run them.

(Results: [`results/robustness_s824.md`](../results/robustness_s824.md); steps in [`process_log.md`](process_log.md), step 15.)

While the robustness checks were running:

> Don't use the distorted maps of India. Use the full map, where we have all of J&K and everything.

(Sent with a screenshot of the top of our national maps, where Jammu & Kashmir and Ladakh were cut off at the edge of their constituencies.)

> Can you see the top of this map of India? It has the full J&K. If you are using maps from official government websites, that is fine; otherwise, make sure these are correct maps of India as per the Indian government.

(Sent with a reference map of India's states and union territories. What was done: [`process_log.md`](process_log.md), step 16.)

> Also add one file for the conclusions, and also add the conclusions to the README, at the top, in the best place possible. I want to present all the conclusions of our study as transparently as possible, in bullet points, so that the person viewing doesn't have to read everything to understand them.

(Result: [`CONCLUSIONS.md`](../CONCLUSIONS.md) and "Conclusions at a glance" near the top of the [README](../README.md).)

> I also want you to create a proper website for this, with a front end where it can be displayed in the best possible way. I don't want the website loaded with a lot of text; it should have proper graphics. It should represent India properly. It should have a modern UI/UX and be really good. Add all the important text that should be there, and be as transparent as possible. Don't make it look like a typical research page stuffed only with text and no visuals. I'll give you a reference website that has done the representation part well (I don't know about their statistics): https://labs.s1d.me/the-eci-project. Don't copy the UI/UX of the entire website; take inspiration from how they represent things in different ways without stuffing everything with text.

(Result: [`site/`](../site/); [`process_log.md`](process_log.md), step 18.)

> Deploy it to delimitation.devvrathans.com instead. I will do the Wrangler login (it is a different Cloudflare account). Remove the GitHub Pages address.

(What was done: [`process_log.md`](process_log.md), step 19.)

> Can you deploy it on Pages instead?

(Wrangler now routes new "Pages" projects to Workers. When asked, the owner chose a classic Pages project. See [`process_log.md`](process_log.md), step 20.)

> Continue working; I will take care of the temperature.

> Do it using half of the workers; I will take care of the temperature.

> OK, then use only 2 workers; it's heating up a lot.

(See [`process_log.md`](process_log.md), steps 21–22. Questions about progress and about the GitHub "About" text are not listed.)

> The redesign and all that is live. Update GitHub and make sure that everything is written correctly. This is a serious project; I don't want wrong wording or anything like that.

(See [`process_log.md`](process_log.md), step 23.)

> Fix everything which you feel needs to be fixed; make sure that the experiment is properly written, documented and attempted. This could become serious later on, so I don't want it to have any gaps. Once you are sure it is ready to publish, prepare a really good, modern, fast-paced motion-graphics video that clearly states the outcomes of the study, and give me a tweet to post with it.

Follow-ups in the same session: save the video to Downloads; add good background music; centre the text inside the boxed labels; a warm-up tweet and the main tweet in lowercase, with the conclusions as ">" bullets and a Title Case heading using "Delimitation" and "Gerrymandering"; add an og:image to the website; "are you sure that we will be able to defend it logically if people cross-question it?"; mention all assumptions in the repo and on the website; credit the West Bengal simulation on the website and in the repo. (See [`process_log.md`](process_log.md), step 24.)
