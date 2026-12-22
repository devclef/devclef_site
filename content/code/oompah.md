+++
title = "oompah, a Ticket Loop for Coding Agents"
date = 2026-12-22
description = "A small dispatcher that hands GitHub issues to coding agents, has another run review the work, and merges it."
author = "Jacob Morgan"
slug = "oompah"
categories = ["Code"]

[taxonomies]
tags = ["automation", "python", "ai", "github"]
+++

I have more side projects than evenings. Coding agents help, but I was still the one picking the next ticket, starting the agent, reading the result, telling it what it missed and pressing merge. For every ticket, in every repo.

So now there is [oompah](https://github.com/devclef/oompah). It's named after the tuba part: the steady beat underneath that tells everyone else when to come in :)

Some things I wanted:

* Write a ticket, walk away, come back to a merged pull request.
* Use more than one agent. I run [Kiro](https://kiro.dev) and Claude Code, plus a local Qwen model when that server is on.
* A separate run reviews the work. The agent that wrote it doesn't get to say it's fine.
* One place to change who does what.

## How it works

It's one Python script, run every minute by cron on each of my [Kiro Crew](https://kiro.dev/docs/crew.md) instances (one per agent, each in its own pod). There is no database and no queue. GitHub is the state: labels say where a ticket is, and hidden comments say which Crew is working on it. If a pod dies halfway, the next tick reads GitHub and carries on. That's the idea anyway, more on that below.

A ticket goes like this:

1. I label an issue `status:ready` and `agent:dev`.
2. A Crew claims it and the agent writes the code.
3. The script pushes the branch and opens the pull request. The agent never sees the GitHub token.
4. When CI is green, a reviewer run checks the change against the ticket.
5. If it passes, it merges. If not, it goes back for a fix run, with the review comments.
6. After too many failed fixes it's marked `status:blocked` and it's my problem.

Who does what is in a `routing.json` in another repo:

{% code(language="json") %}
"platform-dev": {
  "harness": "kiro",
  "reviewer": "claude",
  "escalation": [{ "harness": "claude", "fix_runs": 3 }]
}
{% end %}

Kiro writes, Claude reviews, and if Kiro can't get it right, Claude has a go. The file is read on every tick, so a change is live about a minute after I merge it.

Each role also has a list of paths it may touch. A pull request that changes anything else fails a check. An agent that can edit its own rules doesn't really have any.

## Things I bashed my head against

* **Dying between two writes.** A tick started the run, set the label to in progress, then got killed before it wrote the comment saying whose run it was. Nobody owned the ticket, so nobody finished it. That project stood still for six hours. Now the comment goes first.
* **Too much work per tick.** I turned on Dependabot handling for three repos, which was about 18 open pull requests. Every tick ran past the cron's time limit and was killed, until the cron paused itself. Now a tick has a time budget and the projects take turns.
* **Agents asking questions.** A reviewer stopped after 40 seconds to ask how I'd like to proceed. I wasn't there. It sat holding the only slot on that Crew until someone looked at the dashboard. Now a run that asks a question is cancelled and tried again.
* **GitHub's rate limit.** You get 5,000 requests an hour per account, not per token. Three Crews ticking every minute used about 4,440 of them, mostly to read things that hadn't changed. GitHub doesn't count a `304 Not Modified`, so it now sends ETags. I should have started there.

None of these are AI problems. It's cron, timeouts, locks and rate limits. It's all still a server at the end of the day.

## Does it work?

Mostly! The first version went in on December 20th. Two days later the agents have had about 130 pull requests merged across five of my repos. 40 of those are in oompah itself, so it has built a good part of its own features. This site's redesign is going through it too.

It still gets stuck, and it still needs me. Tickets have to be written properly, since a vague ticket gets you a vague pull request. Some files only I can change. And now and then I have to go and find out why nothing has moved for an hour.

It's rough, but works. The code is [here](https://github.com/devclef/oompah) if you want a look.
