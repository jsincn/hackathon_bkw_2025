import streamlit as st

st.title("Hello Streamlit!")

st.write("Welcome to your basic Streamlit app.")

# Add some interactive elements
name = st.text_input("Enter your name:")
if name:
    st.write(f"Hello, {name}!")

# Add a slider
age = st.slider("Select your age:", 0, 100, 25)
st.write(f"You are {age} years old.")

# Add a button
if st.button("Click me!"):
    st.balloons()
    st.success("Button clicked!")