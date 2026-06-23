# Lecture 5 - Energy Based Models

So far, we've looked at models that try to maximize the closeness to the probability distribution of the data.

Modelling probability distributions is hard because of normalization (ideally, we want to predict high probability for the data, but also decrease probability elsewhere).

So far, we've ensured normalization by making smart choices, either by density form with analytical volume or the model structure.

[SCREENSHOT: requirements of a pdf — non-negativity, normalization. Choosing non-negative functions is easy (|f(x)|, f(x)^2, exp(f(x))) but the functions might not be normalized.]

But this can limit expressiveness of the model.

So we look at a different approach: instead of modelling p(x), we model:

[SCREENSHOT: E_theta(x), the energy function. p_theta(x) = exp(-E_theta(x)) / Z_theta, where Z_theta is the partition function.]

Interesting - this is physics inspired, from Gibbs and Boltzmann.

[SCREENSHOT: Boltzmann distribution, p(x) = (1/Z) exp(-E(x)/kT). In ML we set kT=1. E_theta(x) behaves like physical energy: low energy ⇒ high likelihood. Z 'partitions' the probability mass across all states.]

The exponential function is also a great fit for this approach:

[SCREENSHOT: bullet list — allows large variations in probability without needing E to be non-smooth, log-probability becomes linear in energy so it's easier to optimize, common exponential-family distributions can be written this way, arises under general statistical-physics assumptions like max entropy.]

However, we have not fully solved the problem yet. Z is intractable (contains an integral over all possible data points).

But after a lot of calculus, we end up with a very interesting and meaningful result:

[SCREENSHOT: MLE objective L(theta) = (1/N) sum[-E_theta(x_i)] - log Z_theta. First term: data dependent — pushes energy down at observations. Second term: global — depends on all possible samples, intractable.]

But hold on, this is a chicken-and-egg problem… how do we sample from the model without having trained the model with the samples yet?

Solution: Use Markov Chain Monte Carlo.

[SCREENSHOT: "The trick is: Metropolis-Hastings never needs the actual probability. It only needs to know which points are relatively better."]

The distribution of the steps we take eventually resembles the true probability distribution of the data.

And EBMs give us exactly that, through energy.

[SCREENSHOT: MCMC chain x(0) → x(1) → ... → x(t) ~ p_theta(x). Samples are not iid. Eventually they approximate the stationary distribution.]

Important fact:

[SCREENSHOT: Metropolis-Hastings — propose move, compute acceptance probability, accept/reject. "Important miracle: when computing the acceptance ratio, the partition function cancels."]

No need to know Z.

That's why EBMs are possible at all.

We can also optimize this even further.

[SCREENSHOT: Langevin dynamics — use the gradient of the log density to guide sampling instead of proposing blindly. x_{t+1} = x_t − (η/2)∇E_theta(x_t) + √η·ε, with noise added so it doesn't get stuck.]
