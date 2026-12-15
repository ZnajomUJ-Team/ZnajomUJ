# Rating similarity between survey responses

Compare each person’s stated preferences in the context of the question. Friendship potential is a separate issue. Swapping the answers must leave the grade unchanged.

| Grade | When to assign it | Example |
|---|---|---|
| 2 | Both people clearly express the same preference or say they enjoy the same activity. | Both enjoy competing. One also enjoys playing on a team. |
| 1 | The responses share something specific, but the people differ in how they participate, under what conditions, or how strongly they feel about it. | One plays football and the other watches football matches. |
| 0 | There is too little evidence of a shared preference, or the two people take different roles in an exchange. | One bakes bread and the other plays guitar. |
| −1 | The two choices clearly conflict on the same issue in the same situation. | One likes to set a date several days in advance and the other explicitly dislikes doing so. |

## Borderline cases

**Different activities.** Give 0 if one person mentions running and the other relaxing on the sofa. People rarely list every interest, so omission alone does not imply dislike. Give −1 for a clear conflict, including mutually exclusive meeting times.

**Shared interests.** A topic supplied by the question alone is insufficient. Reading crime novels and watching their film adaptations earn 1 because both people identify a specific shared interest.

**Additional interests.** Keep 2 if both explicitly enjoy concerts, even if one also enjoys cafés. A condition that substantially limits the overlap, such as a seasonal restriction, may justify 1.

**Flexibility.** “A café or a concert, either works” paired with “I’d prefer a concert” earns 1. Enthusiasm for going out together can also justify 1 when the other person suggests a specific outing. “It depends” without a choice earns 0 with `uncertain: true`.

**Roles.** Use each person’s intended role at this meeting. A learner and someone offering to teach the same language have complementary goals. Give 0 and add `different_role`.

**Priorities.** A person’s own choice outweighs group habits. Explicitly opposite choices about what to do first can earn −1. Listing hobbies in a different order alone implies no conflict.

**Negation.** Check what the person rejects. “I don’t like studying in silence. Let’s talk through the material” and “I prefer talking while studying” earn 2.

**Uncertainty.** Set `uncertain: true` when another grade is plausible, even after agreement. Use `grade: null` for a missing grade.
