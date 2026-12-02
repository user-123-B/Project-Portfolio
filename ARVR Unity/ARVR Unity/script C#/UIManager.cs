using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

public class UIManager : MonoBehaviour
{
    public TextMeshProUGUI hintText;

    public void ShowMessage(string msg)
    {
        if (hintText != null)
        {
            hintText.text = msg;
        }
    }
}
