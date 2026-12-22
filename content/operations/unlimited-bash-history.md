+++
title = "Unlimited bash history"
date = 2013-03-25
author = "Jacob Morgan"
slug = "unlimited-bash-history"
categories = ["Operations"]

[taxonomies]
tags = ["configuration"]
+++

Set your bash history to unlimited by adding the following to ~/.bashrc:  

{% code(language="bash") %}
export HISTFILESIZE=  
export HISTSIZE=  
{% end %}
