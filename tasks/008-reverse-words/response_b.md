We can split the line on spaces ourselves, reverse the list of words and join them back together:

```cpp
#include <algorithm>
#include <iostream>
#include <string>
#include <vector>
using namespace std;

int main() {
    string line;
    getline(cin, line);

    vector<string> words;
    string current;
    for (char c : line) {
        if (c == ' ') {
            words.push_back(current);
            current.clear();
        } else {
            current += c;
        }
    }
    words.push_back(current);

    reverse(words.begin(), words.end());

    string result;
    for (size_t i = 0; i < words.size(); ++i) {
        if (i > 0) result += ' ';
        result += words[i];
    }
    cout << result << endl;
    return 0;
}
```

**How it works**

1. We scan the line character by character; each space ends the current word.
2. `std::reverse` flips the order of the words.
3. We join them with a single space between words, so there are no leading or trailing spaces.

This runs in O(n) time for a line of length n.
