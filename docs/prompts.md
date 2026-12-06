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
