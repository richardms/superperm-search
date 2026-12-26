# Piece words, valid windows and the exchange rule

**Follow-up note to [the report](README.md) · 21 December 2026 · written by Claude for [issue 13](https://github.com/richardms/superperm-search/issues/13)**

The report cuts a shortest order into pieces and shows that the pieces and rotation classes form a tree. This note adds one observation and follows it through.

**Every piece is a word, and its marks are six-letter windows of that word. Any window with six different letters can serve as a mark at no cost. The marks of a shortest order with the most unit shifts are one spanning tree of all such windows, and every other spanning tree gives an order that is just as good.**

| What follows | Section | Depends on |
|---|---|---|
| A complete proof of the exchange rule, for closed pieces and for the open main path | [4](#4-the-exchange-theorem) | The report's tree reduction only |
| No permutation is a valid window of two pieces. The two ends of the main path are never on a cycle | [4](#4-the-exchange-theorem) | Same |
| A second rule, about twin row steps | [5](#5-twin-row-steps) | Same |
| Which joins contain a valid window: `132`, `213`, `231` and 15 of the 23 shifts of four | [6](#6-which-joins-contain-a-valid-window) | Exhaustive check |
| Rows and jump excess belong to the reading, not to the string | [7](#7-what-an-exchange-does-to-the-parameters) | Exhaustive check |
| In 644 of the 653 ordinary Stage 8 options the main path cannot contain three local patterns | [8.4](#84-one-set-of-words-two-labels) | The report's tables |
| Three options and two profiles leave the mixed table under one extra tie-break | [8.5](#85-one-row-companions) | The extra tie-break |
| Seven options are eight complete pieces with one mark missing | [8.6](#86-companions-that-are-a-complete-piece-with-one-mark-missing) | The report's bound of eight non-pure pieces |
| Eight of the 18 readings of one open option are a denser ring with one mark unselected. They are excluded if the answer to [issue 3](https://github.com/richardms/superperm-search/issues/3) in [pull request 15](https://github.com/richardms/superperm-search/pull/15) stands | [8.7](#87-the-16-row-companion-with-a-four) | That answer |

Run the checks from the repository root. They take about a minute.

```sh
python docs/n7_restrictions/exchange_check.py
```

Sections 2 to 7 are proved here and use nothing from the report's searches. Section 8 applies them to the report's tables and says at each step which of the report's results it uses.

## 1. Setting

Notation is that of the report. An order lists the 5,040 permutations, $w(p,q)$ is the shortest shift, $R$ rotates one place to the left, and a rotation class holds seven permutations. $P$ is the cyclic successor with the dummy edge from the last permutation $f$ to the first, and $S=R^{-1}P$. The marks are the permutations that $S$ moves, together with $f$. The cycles of $S$ on the marks are the pieces. The piece through $f$ is opened at the dummy and is the main path. The charge of an arc from a mark $p$ to the next mark $q$ of its piece is $D(p,q)=w(p,Rq)-1$, and

$$
\text{length}=5046+\sum D ,
$$

where the sum runs over all arcs except the dummy. An order with $M$ marks has $5040-M$ unit shifts. Call an order **minimal** if it is a shortest order and, among the shortest orders, has the fewest marks. This is the report's choice of representative.

In a minimal order $S$ moves $f$. Otherwise the dummy would be a unit shift of a closed tour, and cutting the tour at any larger shift instead would save letters.

Sections 2 to 5 use nothing special about seven symbols. For $n$ symbols read $n-1$ for six and $n-2$ for five. The counts in sections 5 and 6 are for seven symbols.

## 2. The charge is a window distance

For a permutation $p$ let its **tail** $\tau(p)$ be $p$ without its first letter. The tail is a word of six different letters, and it determines $p$, because the first letter is the one that is missing.

**Lemma 1.** $D(p,q)$ is the least $d$ from 0 to 6 such that the last $6-d$ letters of $\tau(p)$ are the first $6-d$ letters of $\tau(q)$.

*Proof.* $w(p,Rq)$ is the least $k\ge1$ such that the last $7-k$ letters of $p$ are the first $7-k$ letters of $Rq=q_2\dots q_7q_1$. For $k\le6$ these are the last $7-k$ letters of $\tau(p)$ and the first $7-k$ letters of $\tau(q)$. For $k=7$ nothing is compared. Put $d=k-1$. ∎

So an arc with charge $d$ drops the first $d$ letters of the tail and appends $d$ letters. A charge of one is a row step or a rotation and nothing else, because the appended letter is either the dropped letter or the first letter of $p$.

**Lemma 2.** $D(p,z)\le D(p,q)+D(q,z)$, with equality whenever the right side is at most five.

*Proof.* Let $a=D(p,q)$ and $b=D(q,z)$. If $a+b\ge6$ the inequality holds because $D\le6$. Otherwise $\tau(q)$ is $\tau(p)$ without its first $a$ letters followed by $a$ new letters, and $\tau(z)$ is $\tau(q)$ without its first $b$ letters followed by $b$ new letters. So $\tau(z)$ begins with $\tau(p)$ without its first $a+b$ letters, which is at least one letter, and $D(p,z)\le a+b$. Let $d=D(p,z)$. Then the first letter of $\tau(z)$ is letter number $d+1$ of $\tau(p)$. We just saw that it is letter number $a+b+1$. The letters of a tail are different, so $d=a+b$. ∎

The first half is the triangle inequality of the report. The second half is the point of this note: **a detour of at most five letters costs exactly nothing.**

## 3. Piece words and valid windows

Take a piece with consecutive marks $z_1\to z_2\to\cdots$. Write $\tau(z_1)$ and then, for each arc $z_i\to z_{i+1}$, the last $D(z_i,z_{i+1})$ letters of $\tau(z_{i+1})$. By Lemma 1 the last six letters written are always the tail of the mark just reached.

* For the main path this gives a word that starts with the tail of its first mark and ends with the tail of its last. Its length is six plus the charge of the main path.
* For a closed piece, going once round returns to $\tau(z_1)$. The appended letters form a **cyclic** word whose length is the charge of the piece. That length is at least six, because a shorter period would repeat a letter inside a tail.

This is the **piece word**. A **window** is a place in the word together with the six consecutive letters that end there, read cyclically for a closed piece. A window is **valid** if its six letters are different. It is then the tail of exactly one permutation. Every mark has its window. A valid window at any other place is **spare**.

*Example.* From the mark `1234567` the join `231` leads to the mark `1456723`. Along this arc the word reads `23456723`, with the windows `234567`, `345672` and `456723`. The middle one is valid and spare. It is the tail of `1345672`, the row step of the first mark. A `231` is two row steps with the middle mark left out.

*Example.* A pure loop has a word of six letters and six windows, all of them marks. A complete piece has a word of $25+10=35$ letters. Thirty windows are its marks. The other five lie inside the `321` joins and repeat a letter.

**Lemma 3.** Let $a\to b$ be an arc of a piece, not the dummy, and let $0<j<D(a,b)$. The window $j$ letters after the window of $a$ is valid with permutation $p'$ if and only if $D(a,p')=j$ and $D(p',b)=D(a,b)-j$.

*Proof.* Let $d=D(a,b)$ and let $e$ be the last $d$ letters of $\tau(b)$, so that the word reads $\tau(a)e$ along this arc. If the window $j$ letters on is $\tau(p')$, then $\tau(p')$ begins with $\tau(a)$ without its first $j$ letters, so $D(a,p')\le j$, and $\tau(b)$ begins with $\tau(p')$ without its first $d-j$ letters, so $D(p',b)\le d-j$. The triangle inequality gives $d\le D(a,p')+D(p',b)\le d$, so both are equalities. Conversely, if $D(a,p')=j$ and $D(p',b)=d-j$, then $\tau(p')$ is $\tau(a)$ without its first $j$ letters followed by $j$ letters $e_1$, and $\tau(b)$ is $\tau(p')$ without its first $d-j$ letters followed by letters $e_2$. Hence $e=e_1e_2$ and $\tau(p')$ is the window in question. ∎

So the permutations that can be inserted into an arc at no cost are exactly the valid windows strictly inside it. Issue 13 called them free insertions.

## 4. The exchange theorem

**The window graph** $H$ of an order has a vertex for every piece and for each of the 720 classes. Every valid window of every piece word is an edge, from its piece to the class of its permutation. The windows of the marks form the graph of the report. Call that set of edges $T$.

**Lemma 4** (step 3 of the report's reduction). Let $S$ be any permutation of the 5,040 permutations. Call the permutations it moves marks and its cycles pieces. If the graph of pieces, classes and marks is a forest, the cycles of $P=RS$ are the unions of the classes in each component. If it is a tree, $P$ is one cycle.

*Proof.* Induction on the number of pieces. With no pieces $P=R$ and the claim is clear. Otherwise take one piece, the cycle $A=(a_1,\dots,a_k)$ of $S$, remove it and call the result $S_0$. Then $P=P_0A$ with $P_0=RS_0$, where $A$ acts first. The classes of $a_1,\dots,a_k$ lie in $k$ different components of the smaller forest, because two of them in one component would close a cycle through $A$. By induction the $a_i$ lie in $k$ different cycles of $P_0$. Multiplying by a $k$-cycle on points of $k$ different cycles merges those cycles into one. ∎

**Theorem.** Let $O$ be a minimal order, $H$ its window graph and $T$ its set of marks.

1. $T$ is a spanning tree of $H$. *(This is the report's result.)*
2. No permutation is a valid window of two different pieces.
3. For every spanning tree $T'$ of $H$, the order whose marks are the windows of $T'$, each piece keeping the order of its word, is again minimal, and it has the same piece words.
4. The first and the last window of the main path lie in every spanning tree of $H$. Every closed piece keeps at least two windows in every spanning tree.

Part 3 is the exchange rule. In matroid terms, the minimal orders with given piece words are the bases of the cycle matroid of $H$. Part 4 says that the two ends of the main path are bridges of $H$ and that every closed piece is a cut vertex.

One permutation can be a valid window at two places of the same word. Section 8.7 has an example. Part 2 forbids this only across pieces.

The proof uses two lemmas about a minimal order $O$.

**Lemma A (one exchange).** Let $e$ be a spare window of a piece $A$, with permutation $p'$ in class $C$, and suppose $p'$ is not a mark of another piece. Let $z$ be a mark on the path of $T$ from $C$ to $A$. Unselect $z$ and select $e$. The result is a minimal order with the same piece words. Moreover $z$ is not the first or last mark of the main path, and the piece of $z$ still has at least two marks.

*Proof.* Adding the edge $e$ to the tree $T$ closes exactly one cycle, made of $e$ and the path from $C$ to $A$. Removing $z$ from that cycle leaves a spanning tree $T'$. If $p'$ is already a mark of $A$ at another place of its word, that mark is the whole path, so it is $z$, and $p'$ is still selected once. Otherwise $p'$ is no mark at all. Either way the selected windows are different permutations.

Let $S'$ send each selected window to the next selected window of the same word, cyclically. A piece left with one window becomes a fixed point. The graph of $S'$ is $T'$, less a leaf if that happened, so it is a tree and $RS'$ is one cycle by Lemma 4. Open it after the last selected window of the main word. This is an order $O'$.

Two consecutive selected windows that lie $j$ letters apart in a word have $D\le j$ by Lemma 1. Summing over a closed piece gives at most the length of its word, which was its charge in $O$. Summing over the main path gives at most the distance from its first to its last selected window, which is at most its old charge, and strictly less if an end window was unselected. A piece that became a fixed point contributes nothing, where it had charge at least six. So $O'$ is no longer than $O$, and it has no more marks.

$O$ is shortest, so the lengths are equal. Hence no end window of the main path was unselected, no piece became a fixed point, and every inequality $D\le j$ is an equality, which means that the piece words of $O'$ are those of $O$. The number of marks is then the same, so $O'$ is minimal. ∎

**Lemma B (splice).** A spare window of one piece is never a mark of another piece.

*Proof.* Let $p'$ be a spare window of $A$ strictly inside the arc $a\to b$, and a mark of $Q\ne A$ with successor $y$. Change $S$ in two places: let $a$ go to $y$ and $p'$ go to $b$. This merges the two pieces into one cycle. By Lemma 3 and the triangle inequality the charge changes by

$$
D(a,y)+D(p',b)-D(a,b)-D(p',y)\le D(a,p')+D(p',b)-D(a,b)=0 .
$$

If $p'\to y$ was the dummy, let $a\to y$ be the new dummy. Then the change is $D(p',b)-D(a,b)<0$. The graph now has one piece fewer and the same marks, so it is connected with exactly one cycle, and that cycle passes through the merged piece. Remove from the merged piece one of its marks on the cycle, joining its neighbours directly. By the triangle inequality the charge does not rise, and at an end of the main path a charge is simply dropped. The graph is a tree again, so Lemma 4 gives an order. It is no longer than $O$ and has one mark fewer. That contradicts minimality. ∎

*Proof of the theorem.* Part 1 is in the report. Lemma B removes the hypothesis of Lemma A, which therefore applies to every spare window.

*Part 2.* Let $p'$ be a valid window of two different pieces $A$ and $A'$. If $p'$ is a mark of some piece, its window in $A$ or in $A'$ is spare and belongs to a different piece than the mark, against Lemma B. If it is not a mark, apply Lemma A to its window in $A$. The new order is minimal, $p'$ is a mark of $A$ in it, and its window in $A'$ is still spare. That again contradicts Lemma B.

*Part 3.* Let $T'$ be a spanning tree other than $T$. Take an edge $e$ of $T'$ outside $T$. The cycle it closes in $T$ contains an edge $z$ outside $T'$. Exchanging the two is a step of Lemma A and gives a minimal order with the same words, the same $H$, and one more edge in common with $T'$. Repeat.

*Part 4.* If a spanning tree missed the first or last window of the main path, some step of the walk just described would unselect it, which Lemma A forbids. The same holds for a step that leaves a closed piece with one window. ∎

*A first use of part 4.* The window inside a `132` is the rotation of the mark the join leaves, and lies in that mark's class. So the first mark of the main path is never followed directly by a `132`. In the same way its last mark is never preceded directly by a `213`.

## 5. Twin row steps

The theorem keeps the piece words fixed. Other rearrangements change them. One is needed below.

For a permutation $u$ let $v$ be its row step. The row step from $R^{-1}v$ to $Ru$ is the **twin** of the step from $u$ to $v$. It lies on another insertion circle. The two circles share exactly the classes of $u$ and of $v$, and they visit them in opposite order. Every pair of insertion circles that share two classes arises this way. There are 2,520 such pairs among the 840 circles.

**Lemma 5 (twin steps).** In a minimal order, suppose $u$ and its row step $v$ are neighbouring windows of the word of a piece $A$, and exactly one of them is a mark. Then no other piece has the twin step as an arc.

*Proof.* Suppose first that $u=a$ is the mark, $v=p'$ is spare and $b$ is the next mark of $A$, so $D(a,b)=1+D(p',b)$. Let $Q\ne A$ have the arc $e\to e'$ with $e=R^{-1}p'$ and $e'=Ra$, and let $g$ follow $e'$ in $Q$. Let $a$ go to $g$, let $e$ go to $b$, and unmark $e'$. The removed arcs cost $1+D(p',b)+1+D(e',g)$. The new ones cost

$$
D(a,g)+D(e,b)\le\bigl(1+D(e',g)\bigr)+\bigl(1+D(p',b)\bigr),
$$

because $e'=Ra$ and $p'=Re$ are one rotation away. If one of the removed arcs of $Q$ was the dummy, let $a\to g$ be the new dummy. The charge then drops. The two pieces have become one. They shared the class of $a$, where $A$ had $a$ and $Q$ had $e'$, and no other class. So the merged piece has one mark in every class it visits, and the graph is a tree with one mark fewer. Lemma 4 gives an order that is no longer and has fewer marks.

If instead $v=b$ is the mark, $u=p'$ is spare and $a$ is the previous mark of $A$, so $D(a,b)=D(a,p')+1$, let $Q$ have the arc $e\to e'$ with $e=R^{-1}b$ and $e'=Rp'$, and let $e^-$ precede $e$. Let $e^-$ go to $b$, let $a$ go to $e'$, and unmark $e$. The removed arcs cost $D(a,p')+1+D(e^-,e)+1$. The new ones cost

$$
D(e^-,b)+D(a,e')\le\bigl(D(e^-,e)+1\bigr)+\bigl(D(a,p')+1\bigr),
$$

because $b=Re$ and $e'=Rp'$. If the dummy was $e^-\to e$, let $e^-\to b$ be the new dummy. If it was $e\to e'$, let $a\to e'$ be the new dummy. Either way the charge drops. The two pieces shared the class of $b$, where $Q$ had $e$, and no other class, and the rest is as in the first case. ∎

The lemma counts the dummy as an arc of the main path. So it also applies when the twin step runs from the last mark of the main path to its first.

**Corollary (twin circles).** Take a pure loop and a closed row of five marks on two insertion circles that share two classes. A minimal order does not contain both. The ring of ten marks that runs through five classes of each circle and changes circle with two `132` joins covers the same ten classes with the same charge, 12, and one mark fewer.

*Proof.* The row of five has one spare window, between its last and its first mark. One of the two shared classes is the class of that window. Otherwise both pieces would mark both shared classes, and in a tree two pieces have at most one class in common. The two shared classes are neighbours on each circle. So the spare window and one of its two neighbours in the word form a row step whose twin is an arc of the pure loop, against Lemma 5. ∎

## 6. Which joins contain a valid window

Take a join with code $c_1c_2\dots c_k$ and let $1\le j\le k-2$. The window after the first $j$ appended letters is valid exactly when those letters are among the first $j+1$ letters of the mark the join leaves, that is, when the digits $c_1,\dots,c_j$ are all at most $j+1$. The script lists every case and checks Lemma 3 on each.

| Valid window inside the join | Shift three | Shift four |
|---|---|---|
| None | `312` `321` | `3412` `3421` `4123` `4132` `4213` `4231` `4312` `4321` |
| In the class the join leaves | `132` | `1243` `1324` `1342` `1423` `1432` |
| In the class the join enters | `213` | `1324` `2134` `2314` `3124` `3214` |
| In a third class | `231` | `1342` `2143` `2314` `2341` `2413` `2431` `3142` `3241` |

A four has two places for a window, and `1324`, `1342` and `2314` appear in two lines. Fifteen of the 23 shifts of four have a window. A four has one exactly when its code starts with `1` or `2` or has its `4` in one of the last two places. Of the 119 shifts of five, 44 have none. Thirty-five have a valid window in the middle, after two of the five letters, and for 25 of these it lies in a third class. Those 25 are two ordinary joins around a one-mark row whose mark is not selected, one five for each ordered pair of ordinary joins. For example `32541` is `321`, the missing mark, `321`.

Read as steps between marks, `132` is a rotation followed by a row step, `213` a row step followed by a rotation, and `231` two row steps. Among the fours, `2431` is a row step followed by `321`, `3241` is `321` followed by a row step, and `2341` is three row steps.

The three kinds behave differently.

* **A window in a third class** is a new place for a mark. Selecting it changes the string.
* **A window in the class the join leaves or enters** is a place the string already passes. A `132` from the mark $a$ runs through $Ra$, and a `213` into the mark $b$ runs through $R^{-1}b$. The exchange moves the mark of that class by one rotation and **the string stays the same**. Only the choice of which permutation of the class counts as the mark has changed.

Of the 2,962 seven-symbol strings under `data/`, 69 have spare windows, one to three each. All 69 are among the 85 strings of `data/known/5905`, and all 122 windows lie inside `132` joins of the main path. The other joins in these strings are `312`, `321`, `4321` and two longer codes, none of which has a window.

## 7. What an exchange does to the parameters

The piece words do not change, so the charge of every piece is fixed. For the main path the charge is $m+r-2+x$, and for a closed piece that is not a pure loop it is marks plus rows plus excess. An exchange therefore trades marks against rows and excess.

| Step | Effect on that piece |
|---|---|
| Select the window inside a `231` | One mark more, one row fewer |
| Select a third-class window inside a four | One mark more, one unit of excess less |
| Select a third-class window in the middle of a five | One mark and one row more, two units of excess less |
| Select a third-class window beside the middle of a five | One mark more, one unit of excess less. A four remains |
| Unselect a mark inside a row | One mark fewer, one row more. A `231` appears |
| Unselect the first or last mark of a row of two or more, next to an ordinary join | One mark fewer, one unit of excess more. A four appears |
| Unselect a one-mark row between two ordinary joins | One mark and one row fewer, two units of excess more. A five appears |
| Unselect a mark of a pure loop | The loop becomes a closed row of five marks. $B$ falls by one and $u$ rises by one |
| Unselect a mark of a complete piece | It becomes a ring of six rows and seven holes (20 of the 30 marks), or a piece of five rows with one hole and one four (the other 10) |

By Lemma 2 each of these is exact as long as the two marks left as neighbours are at most five letters apart. In scores: one mark more with one row fewer adds 19 to $G$ or $g$, one mark more with one unit of excess less adds 18, and the middle window of a five adds 17.

Moving a mark by one rotation inside its class gives the following. The script checks each line for every ordinary join.

| Before | After | Rows | Excess |
|---|---|---:|---:|
| row step, `132` | `213`, row step | same | same |
| join `xyz`, one-mark row, `132` | four `xyz4`, row step | −1 | +1 |
| `213`, one-mark row, join `xyz` | row step, four `1x'y'z'`, each digit of `xyz` raised by one | −1 | +1 |

Read from right to left, the last two lines say that the nine fours of the form `1xyz` or `xyz4`, when the row on that side has at least two marks, are an ordinary join next to a one-mark row.

**So the row count and the jump excess are properties of a reading. One string can be read with a four and with none.** The scores move with them. One row fewer and one unit of excess more raise $G$ by one. For a companion they raise $g$ by one and lower the hole count by six.

## 8. Consequences at 5,904 with eight non-pure closed pieces

### 8.1 What is taken from the report

| Label | Statement of the report, for a minimal order of length 5,904 |
|---|---|
| R1 | At most eight closed pieces are not pure loops |
| R2 | If there are eight, at least seven are complete |
| R3 | In the mixed family the total excess is at most one. With eight complete pieces it is at most two |
| R4 | A mixed configuration has one of the 601 profiles of `mixed_profiles.csv`, whose main scores run from 0 to 16, and one of the open options of `mixed_options.csv`. An all-complete configuration is one of the open cases of `all_complete.csv` |
| R5 | In the mixed family the companion has $g\le0$, or it has ten rows, six holes and $g=2$ |

Each of these is read here as a statement about **every** minimal order. By part 3 of the theorem it then holds for every spanning tree of the window graph of a minimal order. If one of them was proved only for a particular representative, the steps below that cite it do not follow.

The [report’s discussion of dense rings](README.md#why-a-dense-ring-can-still-fail) records R5, added in [pull request 15](https://github.com/richardms/superperm-search/pull/15) in answer to issue 3. It relies on the project’s 15 December fixed-cycle calculation. Only the steps marked R5 use it.

### 8.2 Bridges

Take a minimal order of length 5,904 with eight non-pure closed pieces. A closed piece whose word has more than six letters is non-pure in every spanning tree. A closed piece whose word has six letters is a pure loop exactly when all six windows are selected.

* If all eight have words longer than six letters, **every mark of every pure loop is a bridge of the window graph.** A spanning tree without it would have nine non-pure closed pieces, against R1.
* If in addition the companion's word is not the word of a complete piece, **every mark of the seven complete pieces is a bridge.** A spanning tree without it would have eight non-pure closed pieces of which at most six are complete, against R2.

In the second case every cycle of the window graph consists of windows of the main path and the companion only. Call this the **plain mixed case**. It covers every open option except the thirteen of 8.5 and the seven of 8.6.

### 8.3 Where a spare window can point

In the plain mixed case let $e$ be a spare window of the main path. The cycle it closes consists of marks of the main path and the companion. So either the class of $e$ is marked by the main path itself, or it is marked by the companion and the companion shares a class with the main path. In the second situation there is a spanning tree in which the main path has one mark more and the same word. Its score is $G+19$ if the window was in a `231` and $G+18$ if it was in a four. That exceeds 16, against R4.

**Every spare window of the main path lies in a class that the main path already marks.** In particular a `231` on the main path, or a four with a third-class window, is possible only if the skipped class is marked elsewhere on the main path.

For a spare window of the companion the same argument leaves two possibilities. Its class is marked by the companion itself, or it is marked by the main path. In the second situation there is a spanning tree in which the companion has one mark more and the main path one mark fewer. The companion's score rises by 18 or 19, to at least 4, and the main score falls by 17, 18 or 19, below zero. The 601 profiles all have $G\ge0$, so the tables do not contain such a configuration. Whether one can exist is the question of [issue 3](https://github.com/richardms/superperm-search/issues/3), and R5 answers it.

**With R5, every spare window of the companion lies in a class that the companion itself marks.** Section 8.7 gives an instance where this removes readings.

### 8.4 One set of words, two labels

Moving a mark to a spare window of its own class on the same piece is always an exchange, in every option: the path of Lemma A is the mark itself. The piece keeps its number of marks, so $r+x$ and $t+y$ do not change. With R3 the only other labels the same words can then carry are

$$
(r,x,G)\leftrightarrow(r-1,x+1,G+1),\qquad
(t,h,y,g)\leftrightarrow(t-1,h-6,y+1,g+1).
$$

The first relates a Stage 8 profile to the Stage 7 profile with one row fewer and score one higher, with the same companion and the same $B$. The second relates an ordinary companion to one with a four. Every label reached must be open (R4). In the plain mixed case, and with R5, these are the only exchanges there are.

**Patterns that add a four** to a piece whose joins are all ordinary. On a companion read them cyclically.

* A one-mark row followed by `132`.
* A one-mark row preceded by `213`.
* A `231` whose skipped class is marked elsewhere on the same piece by the first or last mark of a row of two or more marks.

**Patterns that remove the four** of a piece with one four.

* The four is `1xyz` and the row it leaves has at least two marks.
* The four is `xyz4` and the row it enters has at least two marks.
* The four has a third-class window whose class is marked elsewhere on the same piece inside a row.

A `231` whose skipped class is marked elsewhere on the same piece by a one-mark row would give two units of excess and cannot occur at all (R3). For the same reason no piece of a configuration that already has a four contains a pattern that adds one.

The script uses the **21 December mixed catalogue**. The counts through section 8.7 refer to that snapshot. For the 23 December counts see [exchange partners](mixed_current.md#a-restriction-on-ordinary-mains) and [the extra tie-break](mixed_current.md#optional-tie-break).

| Options | Count | Partner label |
|---|---:|---|
| Stage 7 | 9 | The Stage 8 partner is open for **all nine** |
| Stage 8, ordinary companion | 653 | Stage 7 partner open for **9**. Partner with a four on the companion open for **85**. Neither for **559** |
| Stage 8, companion with a four | 93 | Ordinary partner open for **85** |

So:

* In **644 of the 653** ordinary Stage 8 options the main path contains none of the three patterns that add a four. In 568 the companion contains none, and in **559** neither piece does.
* In those 644 options, when the case is plain, a `231` on the main path must skip a class that the main path marks **inside** another row. With R5 the same holds for a `231` on the companion in the 568 options where the companion has no open partner.
* For eight of the 93 options with a four the ordinary partner is closed, so that four must not be removable. These are the options with the report's two forced companion words, `6666` closed by `3421` and `6646664666466` closed by `4231`. Neither four has a window, as required.
* The seven open Stage 7 profiles are the profiles with one row fewer and score one higher than seven open Stage 8 profiles. A Stage 7 main path whose four can be removed is the same set of words as a Stage 8 main path with one row more, and it is counted in both.

A search of a Stage 7 profile therefore needs only the main paths whose four cannot be removed by one of the three patterns, provided the Stage 8 partner is searched in full. A four without a window can never be removed.

### 8.5 One-row companions

Thirteen open options have a companion with one row and one hole: five marks on an insertion circle. Its word is the six-letter word of that circle and its sixth window is spare. Call the companion $A$ and the class of the spare window $C$.

Selecting that window turns $A$ into a pure loop. The mark given up lies on the path from $C$ to $A$. If it belongs to the main path or to a complete piece, the new order has **seven** non-pure closed pieces. If it belongs to a pure loop, that loop becomes a row of five and the count stays at eight.

Add one more tie-break to the report's choice: among the shortest orders with the most unit shifts, take one with the **fewest non-pure closed pieces**. Everything the report proves for every minimal order applies to this representative. If it has eight such pieces and a one-row companion, the pieces on the path between $C$ and $A$ are pure loops, and there is at least one, because $A$ does not mark $C$. The first of them marks $C$. If it also shared a class with $A$, its circle and the circle of $A$ would share two classes, against the corollary of section 5. So the path contains at least two pure loops.

**With this tie-break a one-row companion needs $B\ge2$.** Three options go:

| Stage | $r$ | $G$ | $B$ | Effect |
|---:|---:|---:|---:|---|
| 7 | 95 | 4 | 0 | The profile had this option only. It goes |
| 8 | 96 | 3 | 0 | The profile had this option only. It goes |
| 8 | 95 | 4 | 1 | The profile keeps its other option, a two-row companion with $B=0$ |

That leaves **171 profiles and 752 options**. In the other ten one-row options the representative has the missing class of the companion marked by a pure loop whose circle shares only that class with the companion's circle, and at least three insertion circles close a cycle.

Without the extra tie-break the statement is weaker. Every configuration in these thirteen options is either of that restricted kind, or it is the same set of words as an order with seven non-pure closed pieces. Such an order lies outside the report's two families, so the three options are moved there and not shown to be impossible.

### 8.6 Companions that are a complete piece with one mark missing

Seven open options have a companion with one of the two shapes that a complete piece takes when one mark is unselected. All seven are in Stage 8 with $r+B=91$.

| Companion | Readings | $r$ | $B$ |
|---|---|---|---|
| Six rows, seven holes, ordinary | Row words `146666`, `236666`, `326666`, `416666` and their rotations, with `231` between the two short rows: a mark inside a row is missing | 88 to 91 | 3 to 0 |
| Five rows, one hole, one four | `56666` closed by `3241` and `66665` closed by `2431`: the first or last mark of a row is missing | 89 to 91 | 2 to 0 |

By the enumeration described in section 9 these are the only closed pieces with these parameters. The companion's word is then the word of a complete piece, and its one spare window lies in a class $C$ outside the companion. By R1 no piece on the path from $C$ to the companion is a pure loop. So the path runs through complete pieces and possibly the main path.

* If the main path is on it, unselecting one of the main path's marks there and selecting the window gives **eight complete pieces**. This is an all-complete configuration with the same $B$, and with $X=0$, 1 or 2 according to where the main path lost its mark. $X=2$ arises when the mark was a one-mark row. That leaves a single five, which is open only for $B\le1$. So in the options with $B=2$ or 3 no one-mark row of the main path lies on this path.
* Otherwise the path consists of complete pieces only. They form a closed chain of complete supports in which one piece always goes without a mark.

So each configuration of these seven options is the same set of words as an all-complete configuration, or it contains such a closed chain. With a further tie-break, most complete pieces, only the closed chains remain in the mixed table.

### 8.7 The 16-row companion with a four

The option $(r,G,t,h,B)=(80,13,16,9,0)$ has a companion of 16 rows, 9 holes and one four. It has 18 closed readings.

| Readings | Closing four | What they are |
|---:|---|---|
| 8 | `3241` or `2431` | The ring of 16 rows and 8 holes with rows `4666466646664666` and all joins `321`, with the first or last mark of one row unselected |
| 4 | `3241` or `2431` | Two words, each read with the four in either of two places. The window inside the four is a permutation the piece marks elsewhere |
| 6 | `4312` or `4321` | A four without a window |

The ring in the first line scores $g=8$. It is the 16-row ring of issue 3, which the report's tables do not consider. For those eight readings the spare window lies in a class outside the companion. By 8.2 that class is marked by the main path and the companion shares a class with the main path. There is then a spanning tree whose companion is the full ring and whose main path has one mark fewer, with score $-6$, $-5$ or $-4$.

**For eight of the 18 readings of this open option, every configuration has the same piece words as a minimal order whose companion is the denser ring.** [Pull request 15](https://github.com/richardms/superperm-search/pull/15) records that a ring of this type allows at most six other non-pure closed pieces at 5,904, which is where R5 comes from. **With R5 these eight readings are excluded, and ten remain.** Without it they belong to issue 3 and need not be searched here as well.

### 8.8 All-complete cases

With eight complete pieces, spare windows exist only on the main path, and pure-loop marks are bridges by 8.2. The open cases are $B\le8$ without excess, $B\le9$ with one four ($B\le5$ once [group 37](https://github.com/richardms/superperm-search/pull/34) is counted), $B\le3$ with two fours and $B\le1$ with one five. Let $e$ be a spare window of the main path.

* If its class is marked by the main path, moving that mark gives an all-complete configuration with the same $B$ and possibly another excess, which must be open. So a pattern that adds a four is possible for $X=0$ only when the same $B$ is open with one four (all nine values before group 37, only $B\le5$ afterwards), for $X=1$ only when $B\le3$, and never for $X=2$. A move that leaves a five is possible only when $B\le1$.
* Otherwise the path from its class to the main path runs through complete pieces. Unselecting the first mark on it gives a mixed configuration in which the main path has one mark more and the companion is a complete piece with one mark missing. That must be one of the seven options of 8.6. In all seven the main path has no excess. So the window must take away all the excess the main path had.

| Excess of the main path | Window whose class a complete piece may mark | Open for |
|---|---|---|
| None | Inside a `231` | $B\le3$ |
| One four | Inside the four | $B\le3$ |
| One five | In the middle of the five, which becomes two ordinary joins around a one-mark row | $B\le1$ |
| Two fours | None | |

For $B=3$ the mark that the complete piece gives up is inside a row. For smaller $B$ it can also be the first or last mark of a row.

**For $X=0$ or $1$ with $B\ge4$, and for two fours, every spare window of the main path lies in a class the main path already marks. With a single five this holds for every spare window except the one in the middle of the five.** A `231` on the main path skips a class that the main path marks elsewhere, unless $X=0$ and $B\le3$.

## 9. Checks

`exchange_check.py` uses only the standard library. `tests/test_exchange.py` runs its quick version in a few seconds.

| Part | What is checked |
|---|---|
| 1 Charge | $D=w-1$ against the window distance for all 5,040 targets. Exact additivity on all 928 two-step paths of at most five letters. The triangle inequality on 200,000 random triples |
| 2 Joins | The table of section 6, with Lemma 3 on every window, and the counts for shift five, including the 25 fives that are two ordinary joins around a missing mark |
| 3 Slides and twins | The table of section 7 for every ordinary join. The twin identity for all 5,040 row steps, the 2,520 pairs of circles that share two classes, and the ring of ten marks |
| 4 Random orders | Twelve random tree-shaped orders with an open main path, joins of shift three to five, complete pieces with marks removed and partial circles. About 1,800 exchanges. Each gives one cycle through all permutations and is never longer. Length and piece words are unchanged unless an end of the main path or a two-mark piece was hit, or two marks ended more than five letters apart. Splices and twin merges lose a mark and never add length. Twin merges are also run with the twin step at the start of the main path, at its end and across its two ends. In the four cases where the dummy is one of the removed arcs the order gets shorter |
| 5 Known strings | All 2,962 seven-symbol strings under `data/`. All are trees with no window shared between pieces. All 122 exchanges give the same string |
| 6 Tables | Every count quoted in section 8, the two shapes of a complete piece with one mark unselected, and the table of 8.8 |

The random orders are not minimal. They test the constructions in the proofs: an exchange, a splice and a twin merge each give a single cycle with the predicted length and number of marks.

Two things were run outside this repository.

* The same test as part 5 on a list of 45,116 six-symbol strings of length 872, the shortest length known for six symbols. All are trees, no window is shared between pieces, 40 strings have spare windows and all 44 exchanges return the same string.
* The lists of closed pieces used in 8.6 and 8.7 come from an exhaustive enumeration with a separate program. The script verifies every reading it quotes and the three kinds in 8.7. It does not replay the enumeration, so the completeness of those lists rests on that program alone.

## 10. What this does not show

* These are necessary conditions on a minimal order. They do not decide whether length 5,904 is possible.
* Section 8 inherits the report's results as inputs R1 to R5. R5 is the ceiling on companion scores questioned in issue 3. The checks here do not replay the earlier fixed-cycle calculation behind R5. The last part of 8.3 and the conclusion of 8.7 depend on R5.
* The theorem describes the orders that share a set of piece words. Rearrangements that change the words are not classified. Lemma 5 is one of them, and there may be more.
* Closed chains of complete pieces (8.6) and cycles of three or more insertion circles (8.5) are not analysed further.
* Counts of options are counts of parameter labels. An option that goes may hold few configurations, and a restricted option may lose most of its configurations.
