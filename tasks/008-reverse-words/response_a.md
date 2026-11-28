Reading the line with `getline` and splitting it with a `stringstream` handles any number of spaces automatically:

```cpp
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

int main() {
    std::string line;
    std::getline(std::cin, line);

    std::istringstream in(line);
    std::vector<std::string> words;
    std::string word;
    while (in >> word) {
        words.push_back(word);
    }

    for (int i = static_cast<int>(words.size()) - 1; i >= 0; --i) {
        std::cout << words[i] << " ";
    }
    std::cout << "\n";
    return 0;
}
```

**Why it works**

- `std::getline` reads the whole line, including spaces.
- `in >> word` skips any run of whitespace, so leading, trailing and repeated spaces never produce empty words.
- We then print the words from last to first.
- If there are no words, the loop does nothing and we print an empty line.
