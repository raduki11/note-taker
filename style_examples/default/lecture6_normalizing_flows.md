# Lecture 6 - Normalizing Flows

We have seen VAEs and that they become hard because the function g (the neural network) is non-linear and non-differentiable.

To solve this we used Variational Inference, ELBO, even switched the paradigm to EBMs.

But what if we force the neural network to be invertible?

But how?

[SCREENSHOT: "Instead of: x = g(z) only, we require: x = g(z) AND z = g⁻¹(x) to both exist."]

z has a known density p_Z(z).

x is obtained by an invertible, differentiable map x = g(z); so z = g⁻¹(x).

Then density of x is:

[SCREENSHOT: p_X(x) = p_Z(g⁻¹(x)) · |det J_{g⁻¹}(x)|, with the Jacobian matrix defined underneath.]

Intuition:

Imagine a sheet of rubber.

Latent space z contains a simple Gaussian. Like a blob of probability mass.

Now your invertible neural network grabs the rubber sheet and stretches it.

The probability mass moves with it.

Suppose one small square gets stretched into a huge region. Probability mass is conserved. Therefore density must decrease.

Suppose a region gets compressed instead. Same mass. Smaller area. Density increases.

The Jacobian determinant tells us exactly how much stretching or compression happened locally.

So we now have a much simpler, nice problem to solve than anything we've seen so far:

[SCREENSHOT: log p_X(x) = log p_Z(z) + log|det J_{g⁻¹}(x)|]

But the illusive question remains the same as in the beginning: HOW do we create g, the invertible neural network?

The answer is a whole different topic, but it has been solved -> RealNVP.

[SCREENSHOT: training with multiple composed bijective layers, g_theta = g_K ∘ g_{K-1} ∘ ... ∘ g_1, with the log-density accumulating a sum of log-determinant terms across layers.]
